import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import re
from config import Config

class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        """Initialize with optional token parameter"""
        self.headers = {}
        self.token = token
        
        if token:
            self.headers['Authorization'] = f'token {token}'
            self.authenticated = True
        else:
            self.authenticated = False
        
        self.base_url = "https://api.github.com"
    
    def get_user_info(self) -> Dict:
        """Get authenticated user information"""
        if not self.token:
            return {'login': 'Anonymous', 'type': 'Unauthenticated'}
        
        url = f"{self.base_url}/user"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                
                # Also get rate limit info
                rate_limits = self.check_rate_limits()
                
                return {
                    'login': data.get('login', 'Unknown'),
                    'name': data.get('name', data.get('login', 'Unknown')),
                    'type': data.get('type', 'User'),
                    'public_repos': data.get('public_repos', 0),
                    'private_repos': data.get('total_private_repos', 0),
                    'rate_limit_remaining': rate_limits['remaining'] if rate_limits else 'Unknown',
                    'avatar_url': data.get('avatar_url', ''),
                    'html_url': data.get('html_url', '')
                }
            elif response.status_code == 401:
                return {'login': 'Invalid Token', 'type': 'Authentication Failed'}
        except Exception as e:
            print(f"Error getting user info: {e}")
        
        return {'login': 'Anonymous', 'type': 'Error'}
    
    def get_user_repositories(self, limit: int = 10) -> List[Dict]:
        """Get user's accessible repositories"""
        if not self.token:
            return []
        
        url = f"{self.base_url}/user/repos"
        params = {
            'sort': 'updated',
            'direction': 'desc',
            'per_page': limit,
            'type': 'all'  # Get all repos user has access to
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                repos = response.json()
                return [
                    {
                        'name': repo['name'],
                        'full_name': repo['full_name'],
                        'html_url': repo['html_url'],
                        'description': repo.get('description', ''),
                        'private': repo.get('private', False),
                        'stars': repo.get('stargazers_count', 0)
                    }
                    for repo in repos
                ]
        except Exception as e:
            print(f"Error getting user repos: {e}")
        
        return []
    
    def check_rate_limits(self) -> Dict:
        """Check current rate limit status"""
        url = f"{self.base_url}/rate_limit"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                core = data['rate']
                
                reset_time = datetime.fromtimestamp(core['reset'])
                return {
                    'limit': core['limit'],
                    'remaining': core['remaining'],
                    'used': core['used'],
                    'reset_time': reset_time.strftime('%H:%M:%S')
                }
        except Exception as e:
            print(f"Error checking rate limits: {e}")
        
        return None
    
    def can_access_repo(self, owner: str, repo: str) -> bool:
        """Check if user has access to the repository"""
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('private', False):
                    print(f"✅ Access granted to private repo: {data['full_name']}")
                else:
                    print(f"✅ Accessing public repo: {data['full_name']}")
                return True
            elif response.status_code == 404:
                print(f"❌ Repository not found or no access: {owner}/{repo}")
                return False
            elif response.status_code == 403:
                print(f"❌ Access forbidden: {owner}/{repo}")
                return False
                
        except Exception as e:
            print(f"❌ Error checking repo access: {e}")
        
        return False
    
    def parse_repo_url(self, repo_url: str) -> tuple:
        """Parse GitHub URL to extract owner and repo name"""
        repo_url = repo_url.strip().rstrip('/')
        
        if repo_url.endswith('.git'):
            repo_url = repo_url[:-4]
        
        if 'github.com' in repo_url:
            parts = repo_url.replace('https://', '').replace('http://', '')
            parts = parts.replace('github.com/', '').split('/')
        else:
            parts = repo_url.split('/')
        
        if len(parts) >= 2:
            return parts[0], parts[1]
        
        raise ValueError(f"Invalid repository URL: {repo_url}")
    
    def parse_github_date(self, date_string: str) -> datetime:
        """Parse GitHub's date format to timezone-aware datetime"""
        if not date_string:
            return None
        
        # Remove 'Z' and add '+00:00' for UTC
        if date_string.endswith('Z'):
            date_string = date_string[:-1] + '+00:00'
        
        # Parse the datetime
        try:
            # Try parsing with timezone
            dt = datetime.fromisoformat(date_string)
        except:
            # Fallback: parse without timezone and add UTC
            dt = datetime.strptime(date_string.replace('T', ' ').split('+')[0].split('Z')[0], 
                                 '%Y-%m-%d %H:%M:%S')
            dt = dt.replace(tzinfo=timezone.utc)
        
        return dt
    
    def fetch_commits(self, owner: str, repo: str, since: datetime, until: datetime) -> List[Dict]:
        """Fetch commits between dates"""
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        
        # Ensure datetimes are timezone-aware (UTC)
        if since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
        
        # Format dates for GitHub API
        since_str = since.strftime('%Y-%m-%dT%H:%M:%SZ')
        until_str = until.strftime('%Y-%m-%dT%H:%M:%SZ')
        
        params = {
            'since': since_str,
            'until': until_str,
            'per_page': 100
        }
        
        print(f"🔍 Fetching commits from {since_str} to {until_str}")
        print(f"📡 URL: {url}")
        
        all_commits = []
        page = 1
        
        while len(all_commits) < Config.MAX_COMMITS:
            params['page'] = page
            
            try:
                response = requests.get(url, headers=self.headers, params=params)
                
                print(f"📊 Response status: {response.status_code}")
                
                # Check rate limiting
                if response.status_code == 403:
                    rate_limit = response.headers.get('X-RateLimit-Remaining', 'Unknown')
                    reset_time = response.headers.get('X-RateLimit-Reset', 'Unknown')
                    print(f"❌ Rate limited! Remaining: {rate_limit}")
                    if reset_time != 'Unknown':
                        reset_dt = datetime.fromtimestamp(int(reset_time))
                        print(f"⏰ Reset at: {reset_dt}")
                    print(f"💡 Add GitHub token to .env file to increase limits")
                    return all_commits
                
                if response.status_code == 404:
                    print(f"❌ Repository not found: {owner}/{repo}")
                    return []
                
                if response.status_code != 200:
                    print(f"❌ Error: {response.status_code}")
                    return all_commits
                
                commits = response.json()
                
                if not commits:
                    if page == 1:
                        print(f"⚠️ No commits found in date range")
                    break
                
                print(f"✅ Page {page}: Found {len(commits)} commits")
                all_commits.extend(commits)
                page += 1
                
                if len(commits) < 100:  # Last page
                    break
                    
            except Exception as e:
                print(f"❌ Error fetching commits: {e}")
                break
        
        print(f"📦 Total commits fetched: {len(all_commits)}")
        return all_commits[:Config.MAX_COMMITS]
    
    def fetch_prs(self, owner: str, repo: str, since: datetime) -> List[Dict]:
        """Fetch merged pull requests"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
        
        # Ensure since is timezone-aware
        if since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        
        params = {
            'state': 'closed',
            'sort': 'updated',
            'direction': 'desc',
            'per_page': 100
        }
        
        print(f"🔍 Fetching PRs since {since.strftime('%Y-%m-%dT%H:%M:%SZ')}")
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            
            if response.status_code != 200:
                print(f"❌ Error fetching PRs: {response.status_code}")
                return []
            
            prs = response.json()
            merged_prs = []
            
            for pr in prs:
                if pr.get('merged_at'):
                    # Parse the merged date with timezone awareness
                    merged_date = self.parse_github_date(pr['merged_at'])
                    
                    if merged_date and merged_date >= since:
                        # Try to get more PR details
                        pr_details = self.get_pr_details(owner, repo, pr['number'])
                        
                        merged_prs.append({
                            'number': pr['number'],
                            'title': pr['title'],
                            'body': pr.get('body', ''),
                            'labels': [label['name'] for label in pr.get('labels', [])],
                            'merged_at': pr['merged_at'],
                            'user': pr['user']['login'],
                            'additions': pr_details.get('additions', 0) if pr_details else 0,
                            'deletions': pr_details.get('deletions', 0) if pr_details else 0,
                            'files_changed': pr_details.get('changed_files', 0) if pr_details else 0
                        })
                        
                        if len(merged_prs) >= Config.MAX_PRS:
                            break
            
            print(f"📦 Total PRs fetched: {len(merged_prs)}")
            return merged_prs
            
        except Exception as e:
            print(f"❌ Error fetching PRs: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_pr_details(self, owner: str, repo: str, pr_number: int) -> Dict:
        """Get detailed PR information"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls/{pr_number}"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                return response.json()
        except:
            pass
        
        return {}
    
    def test_connection(self, owner: str, repo: str) -> bool:
        """Test if we can access the repository"""
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Connected to: {data['full_name']}")
                print(f"⭐ Stars: {data['stargazers_count']}")
                print(f"🔀 Default branch: {data['default_branch']}")
                print(f"📅 Last push: {data.get('pushed_at', 'Unknown')}")
                return True
            else:
                print(f"❌ Cannot access repository: {response.status_code}")
                if response.status_code == 404:
                    print("Repository not found. Check the URL.")
                elif response.status_code == 403:
                    print("Access forbidden. You may need a GitHub token.")
                return False
                
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def fetch_repo_data(self, repo_url: str, days_back: int = None) -> Dict:
        """Main method to fetch all repository data"""
        if days_back is None:
            days_back = Config.DEFAULT_DAYS_BACK
        
        print(f"\n🚀 Starting repository analysis...")
        print(f"📅 Looking back {days_back} days")
        
        try:
            owner, repo = self.parse_repo_url(repo_url)
        except ValueError as e:
            return {
                'error': str(e),
                'repo_info': {},
                'commits': [],
                'prs': [],
                'stats': {}
            }
        
        # Test connection first
        if not self.test_connection(owner, repo):
            return {
                'error': 'Cannot access repository. Check URL or add GitHub token.',
                'repo_info': {'full_name': f'{owner}/{repo}'},
                'commits': [],
                'prs': [],
                'stats': {}
            }
        
        # Calculate date range (use UTC and timezone-aware)
        until = datetime.now(timezone.utc)
        since = until - timedelta(days=days_back)
        
        print(f"📅 Date range: {since.date()} to {until.date()}")
        
        # Get repository info
        repo_info = self.get_repo_info(owner, repo)
        
        # Fetch commits
        commits = self.fetch_commits(owner, repo, since, until)
        
        # Fetch PRs
        prs = self.fetch_prs(owner, repo, since)
        
        # Get latest release
        latest_release = self.get_latest_release(owner, repo)
        
        # If still no data, try fetching without date filter as fallback
        if not commits and not prs:
            print("\n⚠️ No data in date range, trying recent activity...")
            commits = self.fetch_recent_commits(owner, repo, limit=20)
            prs = self.fetch_recent_prs(owner, repo, limit=10)
            
            if commits or prs:
                print("✅ Found recent activity using fallback method")
        
        # Calculate statistics
        contributors = set()
        if commits:
            for commit in commits:
                if commit.get('commit') and commit['commit'].get('author'):
                    name = commit['commit']['author'].get('name')
                    if name:
                        contributors.add(name)
        
        return {
            'repo_info': repo_info,
            'commits': commits,
            'prs': prs,
            'latest_release': latest_release,
            'date_range': {
                'since': since.isoformat(),
                'until': until.isoformat()
            },
            'stats': {
                'total_commits': len(commits),
                'total_prs': len(prs),
                'contributors': len(contributors)
            }
        }
    
    def fetch_recent_commits(self, owner: str, repo: str, limit: int = 20) -> List[Dict]:
        """Fetch recent commits without date filter"""
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        params = {'per_page': min(limit, 100)}
        
        print(f"🔍 Fetching {limit} recent commits (fallback)...")
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                commits = response.json()
                print(f"✅ Found {len(commits)} recent commits")
                return commits
            else:
                print(f"❌ Fallback failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error in fallback: {e}")
        
        return []
    
    def fetch_recent_prs(self, owner: str, repo: str, limit: int = 10) -> List[Dict]:
        """Fetch recent PRs without date filter"""
        url = f"{self.base_url}/repos/{owner}/{repo}/pulls"
        params = {
            'state': 'closed',
            'sort': 'updated',
            'direction': 'desc',
            'per_page': min(limit, 100)
        }
        
        print(f"🔍 Fetching {limit} recent PRs (fallback)...")
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 200:
                prs = response.json()
                merged = []
                for pr in prs:
                    if pr.get('merged_at'):
                        merged.append({
                            'number': pr['number'],
                            'title': pr['title'],
                            'body': pr.get('body', ''),
                            'labels': [label['name'] for label in pr.get('labels', [])],
                            'merged_at': pr['merged_at'],
                            'user': pr['user']['login'],
                            'additions': 0,
                            'deletions': 0,
                            'files_changed': 0
                        })
                print(f"✅ Found {len(merged)} merged PRs")
                return merged[:limit]
            else:
                print(f"❌ Fallback failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error in fallback: {e}")
        
        return []
    
    def get_repo_info(self, owner: str, repo: str) -> Dict:
        """Get repository information"""
        url = f"{self.base_url}/repos/{owner}/{repo}"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                return {
                    'name': data['name'],
                    'full_name': data['full_name'],
                    'description': data.get('description', ''),
                    'stars': data['stargazers_count'],
                    'language': data.get('language', 'Unknown'),
                    'default_branch': data['default_branch'],
                    'topics': data.get('topics', []),
                    'created_at': data['created_at'],
                    'updated_at': data['updated_at'],
                    'pushed_at': data['pushed_at']
                }
        except Exception as e:
            print(f"❌ Error getting repo info: {e}")
        
        return {'full_name': f'{owner}/{repo}'}
    
    def get_latest_release(self, owner: str, repo: str) -> Optional[Dict]:
        """Get the latest release information"""
        url = f"{self.base_url}/repos/{owner}/{repo}/releases/latest"
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                data = response.json()
                return {
                    'tag': data['tag_name'],
                    'name': data.get('name', ''),
                    'published_at': data['published_at'],
                    'body': data.get('body', ''),
                    'html_url': data['html_url']
                }
            elif response.status_code == 404:
                print(f"ℹ️ No releases found for this repository")
        except Exception as e:
            print(f"ℹ️ Could not fetch release info: {e}")
        
        return None