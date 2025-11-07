import json
from datetime import datetime, timedelta
from typing import List, Dict

def load_demo_repos() -> List[Dict]:
    """Load demo repository configurations"""
    return [
        {
            "name": "⚛️ React",
            "url": "https://github.com/facebook/react",
            "description": "Popular UI library"
        },
        {
            "name": "📦 Next.js",
            "url": "https://github.com/vercel/next.js",
            "description": "React framework"
        },
        {
            "name": "💚 Vue",
            "url": "https://github.com/vuejs/core",
            "description": "Progressive framework"
        },
        {
            "name": "🅰️ Angular",
            "url": "https://github.com/angular/angular",
            "description": "Platform for web apps"
        },
        {
            "name": "📱 React Native",
            "url": "https://github.com/facebook/react-native",
            "description": "Mobile framework"
        }
    ]

def format_time_ago(date_str: str) -> str:
    """Format datetime as 'X days ago'"""
    try:
        date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        delta = datetime.now(date.tzinfo) - date
        
        if delta.days > 0:
            return f"{delta.days} day{'s' if delta.days > 1 else ''} ago"
        elif delta.seconds > 3600:
            hours = delta.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        else:
            minutes = delta.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    except:
        return date_str

def export_to_markdown(analysis: Dict) -> str:
    """Export analysis to markdown format"""
    md = f"""# Release Intelligence Report

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## Repository Information
- **Name**: {analysis['repo_data']['repo_info'].get('full_name', 'Unknown')}
- **Period**: {analysis['repo_data']['date_range']['since'][:10]} to {analysis['repo_data']['date_range']['until'][:10]}
- **Total Commits**: {analysis['stats']['total_commits']}
- **Total PRs**: {analysis['stats']['total_prs']}

## Version Information
- **Current**: {analysis['version'].get('current', 'Unknown')}
- **Suggested**: {analysis['version'].get('suggested', 'Unknown')}
- **Bump Type**: {analysis['version'].get('bump_type', 'Unknown')}

## Release Notes
{analysis.get('release_notes', 'No release notes generated')}

## Breaking Changes
{f"Found {analysis['breaking_changes']['count']} breaking changes" if analysis['breaking_changes']['has_breaking'] else "No breaking changes detected"}

## Security Updates
{f"Found {analysis['security']['count']} security fixes" if analysis['security']['has_security_fixes'] else "No security updates"}
"""
    
    if analysis.get('migration_guide'):
        md += f"\n## Migration Guide\n{analysis['migration_guide']}"
    
    return md

def calculate_impact_score(analysis: Dict) -> int:
    """Calculate an impact score for the release"""
    score = 0
    
    # Breaking changes have high impact
    if analysis['breaking_changes']['has_breaking']:
        score += analysis['breaking_changes']['count'] * 10
    
    # Security fixes are important
    if analysis['security']['has_security_fixes']:
        score += analysis['security']['count'] * 8
    
    # Features and improvements
    categories = analysis.get('change_categories', {})
    score += categories.get('features', 0) * 5
    score += categories.get('bugs', 0) * 3
    score += categories.get('improvements', 0) * 2
    
    return min(score, 100)  # Cap at 100