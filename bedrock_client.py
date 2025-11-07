import json
import boto3
from typing import Dict, Optional
from config import Config

class BedrockClient:
    def __init__(self):
        self.client = boto3.client(
            service_name='bedrock-runtime',
            region_name=Config.AWS_REGION,
            aws_access_key_id=Config.AWS_ACCESS_KEY,
            aws_secret_access_key=Config.AWS_SECRET_KEY
        )
    
    def call_model(self, prompt: str, model: str = 'sonnet', max_tokens: int = 4000, temperature: float = 0.3) -> str:
        """Call Bedrock model with prompt"""
        model_id = Config.MODELS.get(model, Config.MODELS['sonnet'])
        
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": temperature,
        })
        
        try:
            response = self.client.invoke_model(
                modelId=model_id,
                body=body
            )
            
            response_body = json.loads(response['body'].read())
            return response_body['content'][0]['text']
        except Exception as e:
            print(f"Bedrock error: {e}")
            return ""
    
    def generate_release_notes(self, repo_data: Dict, style: str = "professional") -> str:
        """Generate release notes from repository data"""
        
        # Prepare commit summary
        commits_summary = self._summarize_commits(repo_data['commits'][:30])
        prs_summary = self._summarize_prs(repo_data['prs'][:20])
        
        style_instructions = {
            'professional': "Use a professional, technical tone suitable for developers",
            'marketing': "Use an exciting, user-friendly tone suitable for product announcements",
            'executive': "Use a concise, high-level tone focusing on business impact",
            'technical': "Use a detailed technical tone with implementation details"
        }
        
        prompt = f"""Generate comprehensive release notes from these GitHub changes.

Repository: {repo_data['repo_info'].get('full_name', 'Unknown')}
Date Range: {repo_data['date_range']['since'][:10]} to {repo_data['date_range']['until'][:10]}
Total Changes: {repo_data['stats']['total_commits']} commits, {repo_data['stats']['total_prs']} PRs

PULL REQUESTS:
{prs_summary}

RECENT COMMITS:
{commits_summary}

Instructions:
1. Create well-organized release notes with clear sections
2. {style_instructions.get(style, style_instructions['professional'])}
3. Group related changes together
4. Highlight the most important changes first
5. Use bullet points for individual items
6. Include PR numbers where available

Format the output with these sections:
## 🎯 Release Highlights
(2-3 most important changes)

## ✨ New Features

## 🐛 Bug Fixes

## 🔧 Improvements

## 📚 Documentation

## 👥 Contributors

Note: Only include sections that have relevant content. Write in past tense."""

        return self.call_model(prompt, model='sonnet')
    
    def detect_breaking_changes(self, repo_data: Dict) -> Dict:
        """Analyze repository data for breaking changes"""
        
        # Collect potential breaking changes
        potential_breaking = []
        
        for pr in repo_data['prs']:
            if any(label.lower() in ['breaking', 'breaking-change', 'major'] 
                   for label in pr.get('labels', [])):
                potential_breaking.append(pr)
        
        for commit in repo_data['commits'][:50]:
            message = commit['commit']['message']
            if any(pattern in message.lower() 
                   for pattern in ['breaking', 'removed', 'deleted', 'renamed']):
                potential_breaking.append(commit)
        
        if not potential_breaking:
            return {'has_breaking': False, 'changes': [], 'summary': 'No breaking changes detected'}
        
        prompt = f"""Analyze these changes for breaking changes that would affect users:

{json.dumps(potential_breaking[:10], indent=2)}

For each breaking change, provide:
1. Description of what changed
2. Severity (Critical/Major/Minor)
3. Who is affected
4. Migration path

Format as JSON with structure:
{{
    "has_breaking": true/false,
    "count": number,
    "changes": [
        {{
            "title": "...",
            "description": "...",
            "severity": "Critical/Major/Minor",
            "affected_users": "...",
            "migration": "..."
        }}
    ],
    "summary": "..."
}}"""

        response = self.call_model(prompt, temperature=0.1)
        
        try:
            return json.loads(response)
        except:
            return {
                'has_breaking': True,
                'count': len(potential_breaking),
                'changes': [],
                'summary': 'Breaking changes detected but could not parse details'
            }
    
    def analyze_security(self, repo_data: Dict) -> Dict:
        """Analyze security implications of changes"""
        
        security_items = []
        
        for pr in repo_data['prs']:
            if any(label.lower() in ['security', 'vulnerability', 'cve'] 
                   for label in pr.get('labels', [])):
                security_items.append(pr)
        
        for commit in repo_data['commits'][:50]:
            message = commit['commit']['message']
            if any(pattern in message.lower() 
                   for pattern in ['security', 'vulnerability', 'cve-', 'fix injection']):
                security_items.append(commit)
        
        if not security_items:
            return {'has_security_fixes': False, 'items': [], 'bulletin': None}
        
        prompt = f"""Analyze these security-related changes:

{json.dumps(security_items[:10], indent=2)}

Generate a security bulletin including:
1. Security fixes implemented
2. Vulnerabilities addressed
3. CVE numbers if mentioned
4. Recommended update urgency

Format as JSON with structure:
{{
    "has_security_fixes": true/false,
    "count": number,
    "severity": "Critical/High/Medium/Low",
    "items": [...],
    "bulletin": "...",
    "update_urgency": "Immediate/High/Medium/Low"
}}"""

        response = self.call_model(prompt, temperature=0.1)
        
        try:
            return json.loads(response)
        except:
            return {
                'has_security_fixes': True,
                'count': len(security_items),
                'items': security_items,
                'bulletin': 'Security updates detected'
            }
    
    def suggest_version(self, repo_data: Dict, current_version: str = "1.0.0") -> Dict:
        """Suggest semantic version based on changes"""
        
        breaking_changes = self.detect_breaking_changes(repo_data)
        
        # Count different types of changes
        features = len([pr for pr in repo_data['prs'] 
                       if any(label in ['feature', 'enhancement'] 
                             for label in pr.get('labels', []))])
        
        fixes = len([pr for pr in repo_data['prs'] 
                    if any(label in ['bug', 'fix', 'bugfix'] 
                          for label in pr.get('labels', []))])
        
        prompt = f"""Based on these changes, suggest the next semantic version:

Current Version: {current_version}
Breaking Changes: {breaking_changes['has_breaking']}
New Features: {features}
Bug Fixes: {fixes}
Total PRs: {len(repo_data['prs'])}

Following semantic versioning (MAJOR.MINOR.PATCH):
- MAJOR: Breaking changes
- MINOR: New features (backward compatible)
- PATCH: Bug fixes

Provide response as JSON:
{{
    "current": "{current_version}",
    "suggested": "X.Y.Z",
    "bump_type": "major/minor/patch",
    "reasoning": "explanation"
}}"""

        response = self.call_model(prompt, temperature=0.1)
        
        try:
            return json.loads(response)
        except:
            # Fallback logic
            import semver
            try:
                ver = semver.VersionInfo.parse(current_version)
                if breaking_changes['has_breaking']:
                    new_ver = str(ver.bump_major())
                    bump = "major"
                elif features > 0:
                    new_ver = str(ver.bump_minor())
                    bump = "minor"
                else:
                    new_ver = str(ver.bump_patch())
                    bump = "patch"
                    
                return {
                    'current': current_version,
                    'suggested': new_ver,
                    'bump_type': bump,
                    'reasoning': f"Breaking: {breaking_changes['has_breaking']}, Features: {features}, Fixes: {fixes}"
                }
            except:
                return {
                    'current': current_version,
                    'suggested': '1.0.1',
                    'bump_type': 'patch',
                    'reasoning': 'Could not parse version'
                }
    
    def generate_migration_guide(self, breaking_changes: Dict) -> str:
        """Generate migration guide for breaking changes"""
        
        if not breaking_changes.get('has_breaking'):
            return "No breaking changes detected - no migration needed."
        
        prompt = f"""Create a detailed migration guide for these breaking changes:

{json.dumps(breaking_changes['changes'], indent=2)}

Include:
1. Overview of breaking changes
2. Step-by-step migration instructions
3. Before/after code examples where applicable
4. Common issues and solutions
5. Testing recommendations

Format as markdown with clear sections and code blocks."""

        return self.call_model(prompt, model='sonnet')
    
    def _summarize_commits(self, commits: list) -> str:
        """Summarize commits for prompt"""
        summary = []
        for commit in commits[:30]:
            message = commit['commit']['message'].split('\n')[0][:100]
            author = commit['commit']['author']['name'] if commit['commit']['author'] else 'Unknown'
            summary.append(f"- {message} (by {author})")
        return '\n'.join(summary)
    
    def _summarize_prs(self, prs: list) -> str:
        """Summarize PRs for prompt"""
        summary = []
        for pr in prs:
            labels = ', '.join(pr['labels']) if pr['labels'] else 'no labels'
            summary.append(
                f"PR #{pr['number']}: {pr['title']}\n"
                f"  Labels: {labels}\n"
                f"  Changes: +{pr.get('additions', 0)} -{pr.get('deletions', 0)}\n"
            )
        return '\n'.join(summary)