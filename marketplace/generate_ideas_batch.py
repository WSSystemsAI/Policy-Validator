#!/usr/bin/env python3
"""Generate a batch of product ideas and export to JSON."""

import sys
sys.stdout.reconfigure(encoding='utf-8')

from idea_generator import IdeaGenerator

def main():
    gen = IdeaGenerator()

    print('Generating product ideas batch...')
    ideas = gen.generate_batch(15, include_curated=True)

    # Export to JSON
    filename = gen.export_ideas('product_ideas_batch.json')

    print(f'Generated {len(ideas)} ideas')
    print(f'Exported to: {filename}')
    print()

    # Print summaries
    for i, idea in enumerate(ideas, 1):
        print(f'{i}. {idea.name}')
        print(f'   Category: {idea.category.value} | Complexity: {idea.complexity}')
        print(f'   Price: ${idea.suggested_price_range[0]}-${idea.suggested_price_range[1]} | Revenue: {idea.revenue_potential}')
        print(f'   {idea.tagline}')
        print()

if __name__ == '__main__':
    main()
