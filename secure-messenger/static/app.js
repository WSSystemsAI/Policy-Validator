/**
 * Secure Messenger - Frontend Application
 * Handles UI interactions and API communication
 */

// Tab Navigation
document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
        // Update active tab
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');

        // Show corresponding content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(tab.dataset.tab).classList.add('active');
    });
});

// Notification System
function showNotification(message, type = 'success') {
    const notification = document.getElementById('notification');
    notification.textContent = message;
    notification.className = `notification ${type}`;

    setTimeout(() => {
        notification.classList.add('hidden');
    }, 3000);
}

// API Helper
async function apiCall(endpoint, data) {
    try {
        const response = await fetch(`/api/${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'API request failed');
        }

        return result;
    } catch (error) {
        showNotification(error.message, 'error');
        throw error;
    }
}

// Key Size Info Update
document.getElementById('key-size').addEventListener('change', (e) => {
    const infoBox = document.getElementById('key-strength-info');
    const descriptions = {
        '2048': '<strong>2048-bit:</strong> Standard security level with ~112 bits of security. Suitable for general use until 2030.',
        '3072': '<strong>3072-bit:</strong> Strong security level with ~128 bits of security. Recommended for sensitive data.',
        '4096': '<strong>4096-bit:</strong> Maximum security level with ~140 bits of security. Recommended for highly sensitive communications.',
    };
    infoBox.innerHTML = descriptions[e.target.value];
});

// Generate Keys
document.getElementById('generate-keys-btn').addEventListener('click', async () => {
    const btn = document.getElementById('generate-keys-btn');
    const keySize = document.getElementById('key-size').value;

    btn.disabled = true;
    btn.textContent = 'Generating...';
    btn.classList.add('loading');

    try {
        const result = await apiCall('generate-keys', { key_size: parseInt(keySize) });

        document.getElementById('public-key-output').value = result.public_key;
        document.getElementById('private-key-output').value = result.private_key;
        document.getElementById('keys-output').classList.remove('hidden');

        showNotification(`${keySize}-bit keypair generated successfully!`);
    } catch (error) {
        console.error('Key generation failed:', error);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Generate New Keypair';
        btn.classList.remove('loading');
    }
});

// Analyze Text for PII
document.getElementById('analyze-btn').addEventListener('click', async () => {
    const text = document.getElementById('message-input').value;

    if (!text.trim()) {
        showNotification('Please enter a message to analyze', 'error');
        return;
    }

    const btn = document.getElementById('analyze-btn');
    btn.disabled = true;
    btn.textContent = 'Analyzing...';

    try {
        const result = await apiCall('analyze', { text });
        displayRiskAnalysis(result.analysis);
    } catch (error) {
        console.error('Analysis failed:', error);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Analyze for PII';
    }
});

// Display Risk Analysis
function displayRiskAnalysis(analysis) {
    const panel = document.getElementById('risk-panel');
    const badge = document.getElementById('risk-badge');
    const details = document.getElementById('risk-details');
    const matches = document.getElementById('pii-matches');
    const recommendations = document.getElementById('recommendations');

    // Update risk level
    panel.className = `risk-panel risk-${analysis.overall_risk.toLowerCase()}`;
    badge.className = `risk-badge ${analysis.overall_risk.toLowerCase()}`;
    badge.textContent = analysis.overall_risk;

    // Risk details
    details.innerHTML = `
        <p><strong>Risk Score:</strong> ${analysis.risk_score}</p>
        <p><strong>Sensitive Items Found:</strong> ${analysis.pii_count}</p>
        ${analysis.pii_types.length > 0 ? `<p><strong>Types:</strong> ${analysis.pii_types.join(', ')}</p>` : ''}
    `;

    // PII matches
    if (analysis.matches.length > 0) {
        matches.innerHTML = '<h4>Detected Sensitive Information:</h4>' +
            analysis.matches.map(m => `
                <div class="pii-item">
                    <span class="pii-type">${m.type}</span>
                    <span class="pii-redacted">${m.redacted}</span>
                    <span class="pii-confidence">${m.confidence}% confidence</span>
                </div>
            `).join('');
    } else {
        matches.innerHTML = '<p style="color: var(--accent-green);">No sensitive information detected.</p>';
    }

    // Recommendations
    recommendations.innerHTML = '<h4>Recommendations:</h4><ul>' +
        analysis.recommendations.map(r => `<li>${r}</li>`).join('') +
        '</ul>';

    // Show warnings
    if (analysis.warnings.length > 0) {
        recommendations.innerHTML = '<div class="warnings" style="margin-bottom: 1rem; color: var(--accent-yellow);">' +
            analysis.warnings.map(w => `<p>⚠ ${w}</p>`).join('') +
            '</div>' + recommendations.innerHTML;
    }

    panel.classList.remove('hidden');
}

// Auto-Redact
document.getElementById('redact-btn').addEventListener('click', async () => {
    const textarea = document.getElementById('message-input');
    const text = textarea.value;

    if (!text.trim()) {
        showNotification('Please enter a message to redact', 'error');
        return;
    }

    const btn = document.getElementById('redact-btn');
    btn.disabled = true;
    btn.textContent = 'Redacting...';

    try {
        const result = await apiCall('redact', { text });
        textarea.value = result.redacted_text;
        showNotification('Sensitive information has been redacted');

        // Re-analyze after redaction
        const analysis = await apiCall('analyze', { text: result.redacted_text });
        displayRiskAnalysis(analysis.analysis);
    } catch (error) {
        console.error('Redaction failed:', error);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Auto-Redact';
    }
});

// Encrypt Message
document.getElementById('encrypt-btn').addEventListener('click', async () => {
    const message = document.getElementById('message-input').value;
    const publicKey = document.getElementById('recipient-key').value;
    const autoRedact = document.getElementById('auto-redact-check').checked;

    if (!message.trim()) {
        showNotification('Please enter a message to encrypt', 'error');
        return;
    }

    if (!publicKey.trim()) {
        showNotification('Please enter the recipient\'s public key', 'error');
        return;
    }

    const btn = document.getElementById('encrypt-btn');
    btn.disabled = true;
    btn.textContent = 'Encrypting...';
    btn.classList.add('loading');

    try {
        const result = await apiCall('encrypt', {
            message,
            public_key: publicKey,
            auto_redact: autoRedact
        });

        document.getElementById('encrypted-message').value = result.encrypted_message;
        document.getElementById('encrypted-output').classList.remove('hidden');

        showNotification('Message encrypted successfully!');
    } catch (error) {
        console.error('Encryption failed:', error);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Encrypt Message';
        btn.classList.remove('loading');
    }
});

// Decrypt Message
document.getElementById('decrypt-btn').addEventListener('click', async () => {
    const encryptedMessage = document.getElementById('encrypted-input').value;
    const privateKey = document.getElementById('private-key-input').value;

    if (!encryptedMessage.trim()) {
        showNotification('Please enter an encrypted message', 'error');
        return;
    }

    if (!privateKey.trim()) {
        showNotification('Please enter your private key', 'error');
        return;
    }

    const btn = document.getElementById('decrypt-btn');
    btn.disabled = true;
    btn.textContent = 'Decrypting...';
    btn.classList.add('loading');

    try {
        const result = await apiCall('decrypt', {
            encrypted_message: encryptedMessage,
            private_key: privateKey
        });

        document.getElementById('decrypted-message').value = result.decrypted_message;
        document.getElementById('decrypted-output').classList.remove('hidden');

        showNotification('Message decrypted successfully!');
    } catch (error) {
        console.error('Decryption failed:', error);
    } finally {
        btn.disabled = false;
        btn.textContent = 'Decrypt Message';
        btn.classList.remove('loading');
    }
});

// Copy to Clipboard
document.getElementById('copy-encrypted').addEventListener('click', () => {
    const textarea = document.getElementById('encrypted-message');
    navigator.clipboard.writeText(textarea.value)
        .then(() => showNotification('Copied to clipboard!'))
        .catch(() => showNotification('Failed to copy', 'error'));
});

document.querySelectorAll('.copy-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        const targetId = btn.dataset.target;
        const textarea = document.getElementById(targetId);
        navigator.clipboard.writeText(textarea.value)
            .then(() => showNotification('Copied to clipboard!'))
            .catch(() => showNotification('Failed to copy', 'error'));
    });
});

// Download Keys
document.getElementById('download-keys-btn')?.addEventListener('click', () => {
    const publicKey = document.getElementById('public-key-output').value;
    const privateKey = document.getElementById('private-key-output').value;

    // Download public key
    downloadFile('public_key.pem', publicKey);

    // Download private key
    setTimeout(() => downloadFile('private_key.pem', privateKey), 100);

    showNotification('Keys downloaded! Keep your private key secure.');
});

function downloadFile(filename, content) {
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Real-time analysis as user types (debounced)
let analysisTimeout;
document.getElementById('message-input').addEventListener('input', (e) => {
    clearTimeout(analysisTimeout);

    if (e.target.value.length > 20) {
        analysisTimeout = setTimeout(async () => {
            try {
                const result = await apiCall('analyze', { text: e.target.value });
                displayRiskAnalysis(result.analysis);
            } catch (error) {
                // Silent fail for real-time analysis
            }
        }, 1000);
    } else {
        document.getElementById('risk-panel').classList.add('hidden');
    }
});

// Initialize
console.log('Secure Messenger initialized');
