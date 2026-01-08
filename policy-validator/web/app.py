"""
Policy-as-Code Validator - Web Interface

Flask-based web UI for uploading and validating access control policies.
"""

import os
import sys
import json
import tempfile
from pathlib import Path
from datetime import datetime

from flask import Flask, render_template, request, jsonify, flash, redirect, url_for
from werkzeug.utils import secure_filename

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from parser import PolicyParser, PolicyParseError
from checkers import PolicyChecker, verify_policy
from reporter import Reporter, OutputFormat
from remediation import RemediationEngine, generate_remediation_report
from models import IssueSeverity, IssueType

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

ALLOWED_EXTENSIONS = {'yaml', 'yml', 'json'}


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Home page with file upload form."""
    return render_template('index.html')


@app.route('/validate', methods=['POST'])
def validate():
    """Validate an uploaded policy file."""
    # Check if file was uploaded
    if 'policy_file' not in request.files:
        flash('No file uploaded', 'error')
        return redirect(url_for('index'))

    file = request.files['policy_file']

    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('index'))

    if not allowed_file(file.filename):
        flash('Invalid file type. Please upload YAML or JSON files.', 'error')
        return redirect(url_for('index'))

    try:
        # Read file content
        content = file.read().decode('utf-8')
        filename = secure_filename(file.filename)

        # Parse policy
        parser = PolicyParser()
        file_format = 'json' if filename.endswith('.json') else 'yaml'
        policy = parser.parse_string(content, file_format=file_format, source=filename)

        # Run verification
        checker = PolicyChecker(policy)
        result = checker.check_all()

        # Generate remediation plans
        engine = RemediationEngine(policy)
        remediations = engine.generate_all_remediations(result.issues)

        # Prepare data for template
        issues_by_severity = {
            'critical': [],
            'high': [],
            'medium': [],
            'low': [],
            'info': []
        }

        for issue, remediation in zip(result.issues, remediations):
            severity_name = issue.severity.name.lower()
            issues_by_severity[severity_name].append({
                'type': issue.type.value,
                'severity': issue.severity.name,
                'message': issue.message,
                'affected': issue.affected_elements[:5],
                'recommendation': issue.recommendation,
                'counterexample': issue.counterexample,
                'remediation': {
                    'summary': remediation.summary,
                    'steps': [
                        {
                            'action': step.action,
                            'description': step.description,
                            'yaml_patch': step.yaml_patch
                        }
                        for step in remediation.steps[:3]  # Top 3 steps
                    ],
                    'warnings': remediation.warnings
                }
            })

        return render_template('results.html',
            policy_id=policy.id,
            policy_name=policy.name,
            filename=filename,
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            total_issues=len(result.issues),
            has_critical=result.has_critical_issues(),
            has_high=result.has_high_issues(),
            issues_by_severity=issues_by_severity,
            summary={
                'subjects': len(policy.subjects),
                'roles': len(policy.roles),
                'bindings': len(policy.role_bindings),
                'sod_constraints': len(policy.sod_constraints)
            }
        )

    except PolicyParseError as e:
        flash(f'Policy parse error: {str(e)}', 'error')
        return redirect(url_for('index'))
    except Exception as e:
        flash(f'Error processing policy: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/api/validate', methods=['POST'])
def api_validate():
    """API endpoint for policy validation (returns JSON)."""
    # Check content type
    if request.is_json:
        # Direct JSON payload
        try:
            data = request.get_json()
            content = data.get('policy')
            file_format = data.get('format', 'yaml')

            if not content:
                return jsonify({'error': 'No policy content provided'}), 400

        except Exception as e:
            return jsonify({'error': f'Invalid JSON: {str(e)}'}), 400

    elif 'policy_file' in request.files:
        # File upload
        file = request.files['policy_file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type'}), 400

        content = file.read().decode('utf-8')
        file_format = 'json' if file.filename.endswith('.json') else 'yaml'

    else:
        return jsonify({'error': 'No policy provided'}), 400

    try:
        # Parse and validate
        parser = PolicyParser()
        policy = parser.parse_string(content, file_format=file_format)

        checker = PolicyChecker(policy)
        result = checker.check_all()

        # Generate remediations
        engine = RemediationEngine(policy)
        remediations = engine.generate_all_remediations(result.issues)

        # Build response
        response = {
            'policy_id': policy.id,
            'policy_name': policy.name,
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_issues': len(result.issues),
                'critical': len([i for i in result.issues if i.severity == IssueSeverity.CRITICAL]),
                'high': len([i for i in result.issues if i.severity == IssueSeverity.HIGH]),
                'medium': len([i for i in result.issues if i.severity == IssueSeverity.MEDIUM]),
                'low': len([i for i in result.issues if i.severity == IssueSeverity.LOW]),
                'info': len([i for i in result.issues if i.severity == IssueSeverity.INFO]),
                'is_safe': result.is_safe,
            },
            'policy_stats': {
                'subjects': len(policy.subjects),
                'roles': len(policy.roles),
                'bindings': len(policy.role_bindings),
                'sod_constraints': len(policy.sod_constraints)
            },
            'issues': []
        }

        for issue, remediation in zip(result.issues, remediations):
            response['issues'].append({
                'type': issue.type.value,
                'severity': issue.severity.name,
                'message': issue.message,
                'affected_elements': issue.affected_elements,
                'recommendation': issue.recommendation,
                'counterexample': issue.counterexample,
                'remediation': {
                    'summary': remediation.summary,
                    'impact': remediation.estimated_impact,
                    'requires_review': remediation.requires_review,
                    'steps': [
                        {
                            'action': step.action,
                            'target_type': step.target_type,
                            'target_id': step.target_id,
                            'description': step.description,
                            'yaml_patch': step.yaml_patch
                        }
                        for step in remediation.steps
                    ],
                    'warnings': remediation.warnings
                }
            })

        return jsonify(response)

    except PolicyParseError as e:
        return jsonify({'error': f'Parse error: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Validation error: {str(e)}'}), 500


@app.route('/examples')
def examples():
    """Show example policies."""
    examples_dir = Path(__file__).parent.parent / 'examples'
    example_files = []

    if examples_dir.exists():
        for f in sorted(examples_dir.glob('*.yaml')):
            example_files.append({
                'name': f.stem.replace('_', ' ').title(),
                'filename': f.name,
                'is_safe': 'safe' in f.name,
                'description': _get_example_description(f.name)
            })

    return render_template('examples.html', examples=example_files)


@app.route('/examples/<filename>')
def view_example(filename):
    """View and validate an example policy."""
    examples_dir = Path(__file__).parent.parent / 'examples'
    file_path = examples_dir / secure_filename(filename)

    if not file_path.exists():
        flash('Example not found', 'error')
        return redirect(url_for('examples'))

    try:
        content = file_path.read_text()
        parser = PolicyParser()
        policy = parser.parse_string(content)

        checker = PolicyChecker(policy)
        result = checker.check_all()

        engine = RemediationEngine(policy)
        remediations = engine.generate_all_remediations(result.issues)

        issues_by_severity = {
            'critical': [],
            'high': [],
            'medium': [],
            'low': [],
            'info': []
        }

        for issue, remediation in zip(result.issues, remediations):
            severity_name = issue.severity.name.lower()
            issues_by_severity[severity_name].append({
                'type': issue.type.value,
                'severity': issue.severity.name,
                'message': issue.message,
                'affected': issue.affected_elements[:5],
                'recommendation': issue.recommendation,
                'counterexample': issue.counterexample,
                'remediation': {
                    'summary': remediation.summary,
                    'steps': [
                        {
                            'action': step.action,
                            'description': step.description,
                            'yaml_patch': step.yaml_patch
                        }
                        for step in remediation.steps[:3]
                    ],
                    'warnings': remediation.warnings
                }
            })

        return render_template('results.html',
            policy_id=policy.id,
            policy_name=policy.name,
            filename=filename,
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            total_issues=len(result.issues),
            has_critical=result.has_critical_issues(),
            has_high=result.has_high_issues(),
            issues_by_severity=issues_by_severity,
            summary={
                'subjects': len(policy.subjects),
                'roles': len(policy.roles),
                'bindings': len(policy.role_bindings),
                'sod_constraints': len(policy.sod_constraints)
            },
            policy_content=content
        )

    except Exception as e:
        flash(f'Error loading example: {str(e)}', 'error')
        return redirect(url_for('examples'))


def _get_example_description(filename):
    """Get description for example files."""
    descriptions = {
        'safe_basic_rbac.yaml': 'Clean RBAC policy with role hierarchy and no critical issues',
        'vuln_sod_violation.yaml': 'Policy with Separation of Duties violations',
        'vuln_conflicting_rules.yaml': 'Policy with ALLOW/DENY rule conflicts',
        'vuln_privilege_escalation.yaml': 'Policy with privilege escalation paths',
        'aws_iam_s3_access.yaml': 'AWS IAM policy for S3 bucket access control',
        'kubernetes_rbac.yaml': 'Kubernetes RBAC for multi-tenant cluster',
        'gcp_iam_bigquery.yaml': 'GCP IAM policy for BigQuery data warehouse',
    }
    return descriptions.get(filename, 'Example policy file')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
