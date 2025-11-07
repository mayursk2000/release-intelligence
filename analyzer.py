import re
from typing import Dict, List
from datetime import datetime
from github_client import GitHubClient
from bedrock_client import BedrockClient
from config import Config

class ReleaseAnalyzer:
    def __init__(self, github_token: str = None):
        """Initialize with optional GitHub token"""
        self.github = GitHubClient(token=github_token)
        self.bedrock = BedrockClient()
        
    def analyze_repository(self, repo_url: str, days_back: int = 7, style: str = "professional") -> Dict:
        """Complete analysis of repository changes"""
        
        # Fetch repository data
        repo_data = self.github.fetch_repo_data(repo_url, days_back)
        
        if 'error' in repo_data:
            return repo_data
        
        if not repo_data['commits'] and not repo_data['prs']:
            return {
                'error': 'No changes found in the specified time range',
                'repo_data': repo_data
            }
        
        # Perform analyses with error handling
        analyses = {
            'repo_data': repo_data,
            'stats': self.calculate_statistics(repo_data),
            'contributors': self.get_top_contributors(repo_data),
            'change_categories': self.categorize_changes(repo_data)
        }
        
        # Try Bedrock analyses with silent error handling
        try:
            analyses['release_notes'] = self.bedrock.generate_release_notes(repo_data, style)
        except Exception:
            analyses['release_notes'] = self.generate_fallback_release_notes(repo_data)
        
        # Enhanced breaking changes detection (doesn't depend on Bedrock initially)
        analyses['breaking_changes'] = self.detect_enhanced_breaking_changes(repo_data)
        
        try:
            analyses['security'] = self.bedrock.analyze_security(repo_data)
        except Exception:
            analyses['security'] = {'has_vulnerabilities': False, 'summary': 'Security analysis unavailable'}
        
        try:
            analyses['version'] = self.bedrock.suggest_version(
                repo_data, 
                repo_data['latest_release']['tag'] if repo_data['latest_release'] else '1.0.0'
            )
        except Exception:
            analyses['version'] = '1.0.0'
        
        # Generate migration guide if needed
        if analyses['breaking_changes']['has_breaking']:
            try:
                analyses['migration_guide'] = self.bedrock.generate_migration_guide(
                    analyses['breaking_changes']
                )
            except Exception:
                analyses['migration_guide'] = self.generate_fallback_migration_guide(
                    analyses['breaking_changes']
                )
        else:
            analyses['migration_guide'] = None
        
        return analyses
    
    def generate_fallback_release_notes(self, repo_data: Dict) -> str:
        """Generate basic release notes when Bedrock is unavailable"""
        notes = f"# Release Notes\n\n"
        notes += f"## Summary\n"
        notes += f"- {len(repo_data['commits'])} commits\n"
        notes += f"- {len(repo_data['prs'])} pull requests merged\n\n"
        
        if repo_data['prs']:
            notes += "## Changes\n\n"
            for pr in repo_data['prs'][:10]:
                notes += f"- {pr['title']} (#{pr['number']})\n"
        
        return notes
    
    def generate_fallback_migration_guide(self, breaking_changes: Dict) -> str:
        """Generate basic migration guide when Bedrock is unavailable"""
        guide = "# Migration Guide\n\n"
        guide += f"This release contains {breaking_changes['count']} breaking change(s).\n\n"
        
        for change in breaking_changes.get('changes', [])[:5]:
            guide += f"## {change['title']}\n\n"
            if change.get('migration_steps'):
                for step in change['migration_steps']:
                    guide += f"- {step}\n"
            guide += "\n"
        
        return guide
    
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
    
    def detect_enhanced_breaking_changes(self, repo_data: Dict) -> Dict:
        """Enhanced detection of breaking changes with detailed analysis"""
        
        breaking_indicators = []
        
        # Patterns to detect breaking changes
        breaking_patterns = {
            'critical': [
                r'BREAKING[\s:-]',
                r'incompatible\s+change',
                r'no\s+longer\s+supported',
                r'removed\s+support',
            ],
            'major': [
                r'deprecated',
                r'renamed\s+to',
                r'moved\s+to',
                r'changed\s+from.*to',
                r'parameter.*required',
            ],
            'minor': [
                r'will\s+be\s+deprecated',
                r'legacy',
                r'obsolete',
            ]
        }
        
        # Check PRs for breaking changes
        for pr in repo_data.get('prs', []):
            pr_text = f"{pr.get('title', '')} {pr.get('body', '')}".lower()
            labels = [label.lower() for label in pr.get('labels', [])]
            
            severity = None
            
            # Check labels first
            if any(label in ['breaking', 'breaking-change', 'bc'] for label in labels):
                severity = 'Major'
            
            # Check content with patterns
            for sev, patterns in breaking_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, pr_text, re.IGNORECASE):
                        if sev == 'critical':
                            severity = 'Critical'
                        elif sev == 'major' and severity != 'Critical':
                            severity = 'Major'
                        elif sev == 'minor' and not severity:
                            severity = 'Minor'
            
            if severity:
                breaking_indicators.append({
                    'source': f"PR #{pr['number']}",
                    'title': pr['title'],
                    'body': pr.get('body', '')[:200],
                    'severity': severity,
                    'type': 'pr',
                    'url': f"https://github.com/{repo_data['repo_info']['full_name']}/pull/{pr['number']}"
                })
        
        # Check commits for breaking changes
        for commit in repo_data.get('commits', [])[:50]:
            commit_msg = commit.get('commit', {}).get('message', '').lower()
            
            severity = None
            
            for sev, patterns in breaking_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, commit_msg, re.IGNORECASE):
                        if sev == 'critical':
                            severity = 'Critical'
                        elif sev == 'major' and severity != 'Critical':
                            severity = 'Major'
                        elif sev == 'minor' and not severity:
                            severity = 'Minor'
            
            if severity:
                breaking_indicators.append({
                    'source': f"Commit {commit['sha'][:7]}",
                    'title': commit_msg.split('\n')[0][:100],
                    'body': commit_msg[:200],
                    'severity': severity,
                    'type': 'commit',
                    'url': commit['html_url']
                })
        
        # If no breaking changes found
        if not breaking_indicators:
            return {
                'has_breaking': False,
                'count': 0,
                'changes': [],
                'summary': 'No breaking changes detected - Safe to deploy!'
            }
        
        # Try to analyze breaking changes with AI for more details
        detailed_changes = None
        try:
            detailed_changes = self.bedrock.analyze_breaking_changes_details(breaking_indicators, repo_data)
        except Exception:
            # Silently fall back to manual analysis
            pass
        
        # If Bedrock analysis fails or returns error, use fallback
        if not detailed_changes or 'error' in detailed_changes:
            detailed_changes = self.create_fallback_breaking_analysis(breaking_indicators)
        
        return detailed_changes
    
    def create_fallback_breaking_analysis(self, indicators: List[Dict]) -> Dict:
        """Create fallback breaking change analysis when AI fails"""
        
        changes = []
        
        for idx, indicator in enumerate(indicators):
            severity = indicator.get('severity', 'Major')
            
            # Determine impact score based on severity
            impact_scores = {'Critical': 9, 'Major': 6, 'Minor': 3}
            impact = impact_scores.get(severity, 5)
            
            # Create detailed change object
            change = {
                'title': indicator['title'],
                'description': f"Breaking change detected in {indicator['source']}. {indicator.get('body', '')}",
                'severity': severity,
                'impact_score': impact,
                'category': self.categorize_breaking_change(indicator['title']),
                'affected_users': '50-75' if severity == 'Critical' else '25-50' if severity == 'Major' else '10-25',
                'affected_files': 'Multiple files may be affected',
                'migration_effort': 'High' if severity == 'Critical' else 'Medium' if severity == 'Major' else 'Low',
                'migration_steps': [
                    f"Review changes in {indicator['source']}",
                    "Update your code to accommodate the changes",
                    "Test thoroughly before deploying",
                    "Consider gradual rollout"
                ],
                'auto_fix_available': False,
                'related_changes': [indicator['source']],
                'source_url': indicator.get('url', '#')
            }
            
            changes.append(change)
        
        # Count by severity
        critical = len([c for c in changes if c['severity'] == 'Critical'])
        major = len([c for c in changes if c['severity'] == 'Major'])
        minor = len([c for c in changes if c['severity'] == 'Minor'])
        
        summary = f"Found {critical} critical, {major} major, and {minor} minor breaking changes"
        
        return {
            'has_breaking': True,
            'count': len(changes),
            'summary': summary,
            'changes': changes,
            'severity_breakdown': {
                'critical': critical,
                'major': major,
                'minor': minor
            }
        }
    
    def categorize_breaking_change(self, title: str) -> str:
        """Categorize breaking change based on title"""
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['api', 'endpoint', 'route', 'method']):
            return 'API'
        elif any(word in title_lower for word in ['database', 'db', 'schema', 'migration']):
            return 'Database'
        elif any(word in title_lower for word in ['config', 'env', 'settings']):
            return 'Configuration'
        elif any(word in title_lower for word in ['dependency', 'package', 'library', 'version']):
            return 'Dependencies'
        else:
            return 'Other'