#!/usr/bin/env python3
"""
Convert Ghost blog backup JSON to Hugo markdown files
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path


def sanitize_filename(title):
    """Create a safe filename from a title"""
    # Remove special characters and replace spaces with hyphens
    filename = re.sub(r'[^\w\s-]', '', title)
    filename = re.sub(r'[-\s]+', '-', filename)
    return filename.lower().strip('-')


def fix_markdown_headers(content):
    """Fix markdown headers by ensuring proper spacing after hash symbols"""
    # Pattern to match headers without proper spacing: #word or ##word etc.
    # This will match 1-6 hash symbols followed directly by non-whitespace
    pattern = r'^(#{1,6})([^\s#])'
    
    # Replace with hash symbols + space + content
    fixed_content = re.sub(pattern, r'\1 \2', content, flags=re.MULTILINE)
    
    return fixed_content


def convert_ghost_date(timestamp):
    """Convert Ghost timestamp to Hugo date format"""
    # Ghost uses milliseconds since epoch
    dt = datetime.fromtimestamp(timestamp / 1000)
    return dt.strftime('%Y-%m-%dT%H:%M:%S%z')


def get_post_tags(post_id, tags_data, posts_tags_data):
    """Get tags for a specific post ID"""
    post_tags = []
    
    # Find all tag IDs associated with this post
    tag_ids = []
    for posts_tag in posts_tags_data:
        if posts_tag.get('post_id') == post_id:
            tag_ids.append(posts_tag.get('tag_id'))
    
    # Find tag names for these IDs
    for tag_id in tag_ids:
        for tag in tags_data:
            if tag.get('id') == tag_id:
                tag_name = tag.get('name')
                if tag_name:
                    post_tags.append(tag_name)
                break
    
    return post_tags


def create_hugo_frontmatter(post, post_tags=None):
    """Create Hugo front matter from Ghost post data"""
    frontmatter = []
    frontmatter.append('---')
    
    # Title
    frontmatter.append(f'title: "{post.get("title", "Untitled")}"')
    
    # Dates
    if 'created_at' in post:
        frontmatter.append(f'date: {convert_ghost_date(post["created_at"])}')
    if 'published_at' in post and post['published_at']:
        frontmatter.append(f'publishDate: {convert_ghost_date(post["published_at"])}')
    if 'updated_at' in post:
        frontmatter.append(f'lastmod: {convert_ghost_date(post["updated_at"])}')
    
    # Draft status
    is_draft = post.get('status', 'published') != 'published'
    frontmatter.append(f'draft: {str(is_draft).lower()}')
    
    # Slug
    if 'slug' in post:
        frontmatter.append(f'slug: "{post["slug"]}"')
    
    # Description/excerpt
    if 'meta_description' in post and post['meta_description']:
        frontmatter.append(f'description: "{post["meta_description"]}"')
    
    # Tags
    if post_tags:
        tags_yaml = ', '.join([f'"{tag}"' for tag in post_tags])
        frontmatter.append(f'tags: [{tags_yaml}]')
    
    frontmatter.append('---')
    return '\n'.join(frontmatter)


def convert_post(post, output_dir, tags_data=None, posts_tags_data=None):
    """Convert a single Ghost post to Hugo markdown"""
    # Get the markdown content
    content = post.get('markdown', '')
    
    # Fix markdown headers to ensure proper spacing
    content = fix_markdown_headers(content)
    
    # Get tags for this post
    post_tags = []
    if tags_data and posts_tags_data and 'id' in post:
        post_tags = get_post_tags(post['id'], tags_data, posts_tags_data)
    
    # Create front matter
    frontmatter = create_hugo_frontmatter(post, post_tags)
    
    # Combine front matter and content
    full_content = frontmatter + '\n\n' + content
    
    # Create filename based on title or slug
    if 'slug' in post:
        filename = post['slug'] + '.md'
    else:
        filename = sanitize_filename(post.get('title', 'untitled')) + '.md'
    
    # Write to file
    output_path = os.path.join(output_dir, filename)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(full_content)
    
    return filename


def parse_arguments():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description='Convert Ghost blog backup JSON to Hugo markdown files',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s backup.json ./content/posts
  %(prog)s /path/to/ghost-backup.json /path/to/hugo/content/blog

The input file should be a Ghost backup JSON file.
The output directory will be created if it doesn't exist.'''
    )
    
    parser.add_argument('input_file', 
                       help='Path to the Ghost backup JSON file')
    parser.add_argument('output_dir',
                       help='Directory where Hugo markdown files will be created')
    
    return parser.parse_args()


def validate_input_file(file_path):
    """Validate the input file exists and is a JSON file"""
    if not os.path.exists(file_path):
        print(f"Error: Input file '{file_path}' does not exist.")
        sys.exit(1)
    
    if not os.path.isfile(file_path):
        print(f"Error: '{file_path}' is not a file.")
        sys.exit(1)
    
    if not file_path.lower().endswith('.json'):
        print(f"Warning: Input file '{file_path}' does not have a .json extension.")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            # Try to read a small portion to check if it's readable
            f.read(1)
    except (IOError, UnicodeDecodeError) as e:
        print(f"Error: Cannot read input file '{file_path}': {str(e)}")
        sys.exit(1)


def main():
    # Parse command-line arguments
    args = parse_arguments()
    ghost_backup_path = args.input_file
    output_dir = args.output_dir
    
    # Validate input file
    validate_input_file(ghost_backup_path)
    
    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Load Ghost backup
    print(f"Loading Ghost backup from: {ghost_backup_path}")
    try:
        with open(ghost_backup_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file '{ghost_backup_path}': {str(e)}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to load '{ghost_backup_path}': {str(e)}")
        sys.exit(1)
    
    # Extract posts
    try:
        posts = data['db'][0]['data']['posts']
        print(f"Found {len(posts)} posts to convert")
    except (KeyError, IndexError) as e:
        print(f"Error: Invalid Ghost backup format. Expected structure not found: {str(e)}")
        sys.exit(1)
    
    # Extract tags and posts_tags data (optional, may not exist in all backups)
    tags_data = []
    posts_tags_data = []
    try:
        tags_data = data['db'][0]['data'].get('tags', [])
        posts_tags_data = data['db'][0]['data'].get('posts_tags', [])
        if tags_data:
            print(f"Found {len(tags_data)} tags")
        else:
            print("No tags found in backup")
    except (KeyError, IndexError):
        print("Warning: Could not extract tags data from backup")
    
    # Convert each post
    converted = 0
    for post in posts:
        try:
            filename = convert_post(post, output_dir, tags_data, posts_tags_data)
            print(f"✓ Converted: {filename}")
            converted += 1
        except Exception as e:
            print(f"✗ Error converting post '{post.get('title', 'Unknown')}': {str(e)}")
    
    print(f"\nConversion complete! Converted {converted}/{len(posts)} posts")
    print(f"Output directory: {output_dir}")


if __name__ == '__main__':
    main()