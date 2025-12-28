#!/usr/bin/env python3
"""
Convert Word documents (.docx) to Markdown format.

Preserves document structure including headings, lists, tables, and formatting.
"""

import os
import sys
import argparse
import re
from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.style import WD_STYLE_TYPE


def get_heading_level(paragraph):
    """
    Determine Markdown heading level from Word paragraph style.
    
    Args:
        paragraph: docx paragraph object
        
    Returns:
        int: Heading level (1-6), or 0 if not a heading
    """
    # Handle case where style might be None
    if paragraph.style is None:
        return 0
    
    style_name = paragraph.style.name.lower()
    
    # Check for built-in heading styles
    if 'heading 1' in style_name or paragraph.style.name == 'Title':
        return 1
    elif 'heading 2' in style_name:
        return 2
    elif 'heading 3' in style_name:
        return 3
    elif 'heading 4' in style_name:
        return 4
    elif 'heading 5' in style_name:
        return 5
    elif 'heading 6' in style_name:
        return 6
    
    # Check if paragraph is formatted as heading (bold + larger font)
    if paragraph.runs:
        first_run = paragraph.runs[0]
        if first_run.bold and first_run.font.size and first_run.font.size > Pt(12):
            # Try to infer level from font size
            size = first_run.font.size.pt
            if size >= 24:
                return 1
            elif size >= 20:
                return 2
            elif size >= 16:
                return 3
            elif size >= 14:
                return 4
    
    return 0


def format_run(run):
    """
    Convert a Word run (text with formatting) to Markdown.
    
    Args:
        run: docx run object
        
    Returns:
        str: Formatted text in Markdown
    """
    text = run.text
    
    # Apply formatting
    if run.bold and run.italic:
        return f"***{text}***"
    elif run.bold:
        return f"**{text}**"
    elif run.italic:
        return f"*{text}*"
    else:
        return text


def format_paragraph(paragraph):
    """
    Convert a Word paragraph to Markdown format.
    
    Args:
        paragraph: docx paragraph object
        
    Returns:
        str: Markdown formatted paragraph
    """
    # Check if it's a heading
    heading_level = get_heading_level(paragraph)
    if heading_level > 0:
        # Extract text from all runs
        text = ''.join(format_run(run) for run in paragraph.runs).strip()
        return f"{'#' * heading_level} {text}\n"
    
    # Check if it's a list item
    if paragraph.style and paragraph.style.name.startswith('List'):
        # Determine list marker
        if 'Number' in paragraph.style.name or 'numbered' in paragraph.style.name.lower():
            marker = "1."
        else:
            marker = "-"
        
        # Extract text
        text = ''.join(format_run(run) for run in paragraph.runs).strip()
        indent = "  " * (getattr(paragraph, '_list_level', 0) or 0)
        return f"{indent}{marker} {text}\n"
    
    # Check if paragraph has list formatting (even without List style)
    if paragraph._element.pPr is not None:
        numPr = paragraph._element.pPr.numPr
        if numPr is not None:
            # It's a list item
            # Determine if numbered or bulleted based on numId
            marker = "-"  # Default to bullet
            text = ''.join(format_run(run) for run in paragraph.runs).strip()
            return f"{marker} {text}\n"
    
    # Regular paragraph
    if paragraph.runs:
        text = ''.join(format_run(run) for run in paragraph.runs).strip()
        if text:  # Only return non-empty paragraphs
            return f"{text}\n\n"
    
    return "\n"


def format_table(table):
    """
    Convert a Word table to Markdown table format.
    
    Args:
        table: docx table object
        
    Returns:
        str: Markdown table
    """
    if not table.rows:
        return ""
    
    markdown_lines = []
    
    # Get all rows
    rows_data = []
    for row in table.rows:
        cells = [''.join(format_run(run) for run in cell.paragraphs[0].runs).strip() 
                if cell.paragraphs else '' 
                for cell in row.cells]
        rows_data.append(cells)
    
    if not rows_data:
        return ""
    
    # Determine column count (use first row)
    num_cols = len(rows_data[0])
    
    # Header row
    header = rows_data[0]
    markdown_lines.append("| " + " | ".join(header) + " |")
    
    # Separator row
    markdown_lines.append("| " + " | ".join(["---"] * num_cols) + " |")
    
    # Data rows
    for row in rows_data[1:]:
        # Pad row if necessary
        while len(row) < num_cols:
            row.append("")
        markdown_lines.append("| " + " | ".join(row) + " |")
    
    return "\n".join(markdown_lines) + "\n\n"


def convert_docx_to_markdown(docx_path, output_path):
    """
    Convert a Word document to Markdown format.
    
    Args:
        docx_path: Path to input .docx file
        output_path: Path to output .md file
    """
    try:
        doc = Document(docx_path)
    except Exception as e:
        print(f"Error reading {docx_path}: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Build a list of elements in order (paragraphs and tables)
    markdown_content = []
    para_index = 0
    table_index = 0
    
    # Iterate through body elements in document order
    for element in doc.element.body:
        tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
        
        if tag_name == 'p':
            # Process paragraph
            if para_index < len(doc.paragraphs):
                para = doc.paragraphs[para_index]
                formatted = format_paragraph(para)
                if formatted:
                    markdown_content.append(formatted)
                para_index += 1
        elif tag_name == 'tbl':
            # Process table
            if table_index < len(doc.tables):
                table = doc.tables[table_index]
                formatted = format_table(table)
                if formatted:
                    markdown_content.append(formatted)
                table_index += 1
    
    # Join and clean up multiple blank lines
    markdown_text = ''.join(markdown_content)
    markdown_text = re.sub(r'\n{3,}', '\n\n', markdown_text)
    markdown_text = markdown_text.strip() + '\n'
    
    # Write to output file
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_text)
        print(f"Successfully converted {docx_path} to {output_path}")
    except Exception as e:
        print(f"Error writing {output_path}: {e}", file=sys.stderr)
        sys.exit(1)


def sanitize_filename(filename):
    """
    Convert Word document filename to Markdown filename.
    
    Args:
        filename: Original filename (may contain spaces, commas, etc.)
        
    Returns:
        str: Sanitized filename with .md extension
    """
    # Remove .docx extension
    base = filename.replace('.docx', '')
    
    # Replace problematic characters with hyphens
    base = re.sub(r'[,\s&]+', '-', base)
    base = re.sub(r'-+', '-', base)  # Replace multiple hyphens with single
    base = base.strip('-')  # Remove leading/trailing hyphens
    
    return f"{base}.md"


def main():
    parser = argparse.ArgumentParser(
        description='Convert Word documents (.docx) to Markdown format'
    )
    parser.add_argument(
        'input',
        type=str,
        help='Input .docx file path'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output .md file path (default: input filename with .md extension)'
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    if not input_path.suffix.lower() == '.docx':
        print(f"Error: Input file must be a .docx file: {input_path}", file=sys.stderr)
        sys.exit(1)
    
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.parent / sanitize_filename(input_path.name)
    
    convert_docx_to_markdown(input_path, output_path)


if __name__ == '__main__':
    main()

