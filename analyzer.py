import re
from typing import Dict, List
from datetime import datetime
from config import Config
from github_client import GitHubClient
from bedrock_client import BedrockClient

class ReleaseAnalyzer:
    def __init__(self):
        self.github = GitHubClient()
        self.bedrock = BedrockClient()
        
    def analyze_repository(self, repo_url: str, days_back: int = 7) -> Dict:
        """Complete analysis of repository changes"""
        
        # Fetch repository data
        repo_data = self.github.fetch_repo_data(repo_url, days_back)
        
        if not repo_data['commits'] and not repo_data['prs']:
            return {
                'error': 'No changes found in the specified time range',
                'repo_data': repo_data
            }
        
        # Perform analyses
        analyses = {
            'repo_data': repo_data,
            'release_notes': self.bedrock.generate_release_notes(repo_data),
            'breaking_changes': self.bedrock.detect_breaking_changes(repo_data),
            'security': self.bedrock.analyze_security(repo_data),
            'version': self.bedrock.suggest_version(
                repo_data, 
                repo_data['latest_release']['tag'] if repo_data['latest_release'] else '1.0.0'
            ),
            'stats': self.calculate_statistics(repo_data),
            'contributors': self.get_top_contributors(repo_data),
            'change_categories': self.categorize_changes(repo_data)
        }
        
        # Generate migration guide if needed
        if analyses['breaking_changes']['has_breaking']:
            analyses['migration_guide'] = self.bedrock.generate_migration_guide(
                analyses['breaking_changes']
            )
        else:
            analyses['migration_guide'] = None
        
        return analyses
    
    def calculate_statistics(self, repo_data: Dict) -> Dict:
        """Calculate repository statistics"""
    
        commits = repo_data['commits']
        prs = repo_data['prs']
        
        # Calculate commit frequency
        if commits:
            dates = []
            for c in commits:
                if c.get('commit') and c['commit'].get('author') and c['commit']['author'].get('date'):
                    # Parse date with timezone awareness
                    date_str = c['commit']['author']['date']
                    if date_str.endswith('Z'):
                        date_str = date_str[:-1] + '+00:00'
                    try:
                        dt = datetime.fromisoformat(date_str)
                        dates.append(dt)
                    except:
                        pass
            
            if dates:
                time_span = (max(dates) - min(dates)).days or 1
                commits_per_day = len(commits) / time_span
            else:
                commits_per_day = 0
        else:
            commits_per_day = 0
        
        # Calculate code churn
        total_additions = sum(pr.get('additions', 0) for pr in prs)
        total_deletions = sum(pr.get('deletions', 0) for pr in prs)
        
        return {
            'commits_per_day': round(commits_per_day, 1),
            'total_commits': len(commits),
            'total_prs': len(prs),
            'code_additions': total_additions,
            'code_deletions': total_deletions,
            'code_churn': total_additions + total_deletions,
            'avg_pr_size': round((total_additions + total_deletions) / len(prs), 1) if prs else 0
        }
    
    def get_top_contributors(self, repo_data: Dict) -> List[Dict]:
        """Get top contributors from commits"""
        
        contributor_counts = {}
        
        for commit in repo_data['commits']:
            if commit['commit']['author']:
                author = commit['commit']['author']['name']
                contributor_counts[author] = contributor_counts.get(author, 0) + 1
        
        # Sort by contribution count
        top_contributors = sorted(
            contributor_counts.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:10]
        
        return [
            {'name': name, 'commits': count} 
            for name, count in top_contributors
        ]
    
    def categorize_changes(self, repo_data: Dict) -> Dict:
        """Categorize PRs and commits"""
        
        categories = {
            'features': 0,
            'bugs': 0,
            'documentation': 0,
            'refactoring': 0,
            'testing': 0,
            'dependencies': 0,
            'other': 0
        }
        
        # Categorize PRs by labels
        for pr in repo_data['prs']:
            labels = [label.lower() for label in pr.get('labels', [])]
            
            if any(l in ['feature', 'enhancement', 'new'] for l in labels):
                categories['features'] += 1
            elif any(l in ['bug', 'fix', 'bugfix'] for l in labels):
                categories['bugs'] += 1
            elif any(l in ['docs', 'documentation'] for l in labels):
                categories['documentation'] += 1
            elif any(l in ['refactor', 'refactoring'] for l in labels):
                categories['refactoring'] += 1
            elif any(l in ['test', 'testing'] for l in labels):
                categories['testing'] += 1
            elif any(l in ['dependencies', 'deps'] for l in labels):
                categories['dependencies'] += 1
            else:
                # Try to categorize by title
                title_lower = pr['title'].lower()
                if any(word in title_lower for word in ['add', 'feature', 'implement']):
                    categories['features'] += 1
                elif any(word in title_lower for word in ['fix', 'bug', 'issue']):
                    categories['bugs'] += 1
                elif any(word in title_lower for word in ['docs', 'readme']):
                    categories['documentation'] += 1
                elif any(word in title_lower for word in ['refactor', 'cleanup']):
                    categories['refactoring'] += 1
                elif any(word in title_lower for word in ['test', 'spec']):
                    categories['testing'] += 1
                elif any(word in title_lower for word in ['dependency', 'package', 'bump']):
                    categories['dependencies'] += 1
                else:
                    categories['other'] += 1
        
        return categories