# Ghost to Hugo Converter

A Python script that converts Ghost blog backup JSON files to Hugo-compatible markdown format with proper YAML front matter.

## Features

- **Complete Post Conversion**: Extracts all posts from Ghost backup JSON and converts to Hugo markdown
- **YAML Front Matter**: Generates proper Hugo front matter with all metadata
- **Tag Support**: Extracts and maps Ghost tags to Hugo format
- **Markdown Processing**: Fixes markdown headers to ensure proper spacing
- **Safe Filenames**: Creates filesystem-safe filenames from post titles/slugs
- **Draft Status**: Properly converts Ghost post status to Hugo draft/published state
- **Date Handling**: Converts Ghost timestamps to Hugo-compatible date formats
- **Validation**: Comprehensive input validation and error handling

## Usage

```bash
python3 ghost_to_hugo.py <ghost-backup.json> <output-directory>
```

### Get Help

```bash
python3 ghost_to_hugo.py --help
```

## Examples

```bash
# Convert Ghost backup to Hugo posts
python3 ghost_to_hugo.py my-blog.ghost.2024-01-01.json ./content/posts

# Convert with full paths
python3 ghost_to_hugo.py /path/to/backup.json /path/to/hugo/content/blog
```

Use a fresh output directory for each conversion. An existing filename or duplicate slug produces an error and leaves the existing file intact. The command exits with status 1 if any post fails to convert.

Only published posts with public visibility (or older exports with no visibility field) are eligible for publication. Restricted posts are written as drafts. Keep the conversion directory private and review drafts before building with Hugo’s draft option. Internal tags are omitted. Posts with no Markdown body are reported as unsupported.

## Field Mapping

The script maps Ghost post fields to Hugo front matter:

| Ghost Field | Hugo Front Matter | Notes |
|-------------|------------------|-------|
| `title` | `title` | Quoted string |
| `created_at` | `date` | ISO 8601 format |
| `published_at` | `publishDate` | ISO 8601 format |
| `updated_at` | `lastmod` | ISO 8601 format |
| `status` | `draft` | `published` and public → `false`, others → `true` |
| `slug` | `slug` | URL-safe identifier |
| `meta_description` | `description` | SEO description |
| Ghost tags | `tags` | Array of tag names |
| `markdown` | Post content | Processed markdown body |

## Output Format

Each converted post becomes a Hugo markdown file with structure:

```markdown
---
title: "Post Title"
date: 2024-01-01T12:00:00+0000
publishDate: 2024-01-01T12:00:00+0000
lastmod: 2024-01-01T13:00:00+0000
draft: false
slug: "post-slug"
description: "Post description"
tags: ["tag1", "tag2"]
---

Post content here...
```

## Requirements

- **Python 3.x** (uses standard library only)
- **Ghost backup JSON file** (exported from Ghost admin)
- **Output directory** (created automatically if needed)

## Error Handling

The script includes comprehensive validation:
- Validates input file existence and readability
- Checks JSON format and Ghost backup structure
- Handles missing or malformed data gracefully
- Reports conversion progress and any errors encountered