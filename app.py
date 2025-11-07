import streamlit as st
import json
import re
from datetime import datetime
from typing import Optional, Dict, List

# Page config
st.set_page_config(
    page_title="Release Intelligence Platform",
    page_icon="🚀",
    layout="wide"
)

# Initialize session state
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
if 'repo_url' not in st.session_state:
    st.session_state.repo_url = ""
if 'github_token' not in st.session_state:
    st.session_state.github_token = ""
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user_info' not in st.session_state:
    st.session_state.user_info = None

def validate_github_token(token: str):
    """Validate GitHub token and return user info"""
    from github_client import GitHubClient
    
    if not token:
        return False, None
    
    # Basic format validation
    if not token.startswith('ghp_') and not token.startswith('github_pat_'):
        return False, {'error': 'Invalid token format'}
    
    client = GitHubClient(token=token)
    user_info = client.get_user_info()
    
    if user_info and user_info.get('login') not in ['Anonymous', 'Invalid Token']:
        return True, user_info
    return False, user_info

def render_authentication_page():
    """Render the authentication page"""
    st.markdown("""
    <style>
    .auth-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        margin: 2rem 0;
    }
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("# 🚀 Release Intelligence Platform")
        st.markdown("### Authenticate to Continue")
        
        # Info box
        st.info("""
        🔒 **Why Authentication?**
        - Access your private repositories
        - Higher API rate limits (5000 vs 60 requests/hour)
        - Personalized repository suggestions
        - Secure, session-based access
        """)
        
        # Token input
        github_token = st.text_input(
            "GitHub Personal Access Token",
            type="password",
            placeholder="ghp_xxxxxxxxxxxxxxxxxxxx",
            help="Your token is only stored in your session and never saved permanently",
            key="auth_token_input"
        )
        
        col1a, col1b = st.columns(2)
        
        with col1a:
            if st.button("🔐 Authenticate", type="primary", use_container_width=True):
                if github_token:
                    with st.spinner("Validating token..."):
                        valid, user_info = validate_github_token(github_token)
                        
                        if valid:
                            st.session_state.github_token = github_token
                            st.session_state.authenticated = True
                            st.session_state.user_info = user_info
                            st.success(f"✅ Welcome, **{user_info['login']}**!")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error("❌ Invalid token. Please check and try again.")
                            if user_info and 'error' in user_info:
                                st.error(f"Error: {user_info['error']}")
                else:
                    st.warning("Please enter a GitHub token")
        
        with col1b:
            if st.button("🚫 Continue Without Token", use_container_width=True):
                st.warning("⚠️ Limited access: Public repos only, 60 requests/hour limit")
                st.session_state.authenticated = True
                st.session_state.user_info = {'login': 'Anonymous', 'type': 'Unauthenticated'}
                st.rerun()
        
        # How to get token
        with st.expander("📖 How to get a GitHub Token"):
            st.markdown("""
            ### Quick Steps:
            1. Go to **[GitHub Settings → Tokens](https://github.com/settings/tokens)**
            2. Click **'Generate new token (classic)'**
            3. Give it a descriptive name: `Release Intelligence`
            4. Select these scopes:
               - ✅ **repo** - Full control of private repositories
               - ✅ **read:org** - Read org and team membership
            5. Click **'Generate token'** at the bottom
            6. **Copy the token immediately** (you won't see it again!)
            7. Paste it above and click Authenticate
            
            ### Token Permissions Explained:
            - **repo**: Access commit status, code, issues, pull requests
            - **read:org**: Read organization repositories
            
            ### 🔒 Security Note:
            Your token gives access to your repositories. Keep it secure and never share it!
            """)
        
        # Demo mode
        st.markdown("---")
        st.markdown("### 🎮 Demo Mode")
        if st.button("Try with Demo Token (Limited)", use_container_width=True):
            st.info("Using demo mode with limited access to public repos only")
            st.session_state.authenticated = True
            st.session_state.user_info = {'login': 'DemoUser', 'type': 'Demo'}
            st.session_state.github_token = ""
            st.rerun()

def render_analysis_page():
    """Render the main analysis page"""
    # Header with user info
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.markdown("# 🚀 Release Intelligence Platform")
    
    with col2:
        if st.session_state.user_info:
            st.markdown(f"**👤 {st.session_state.user_info['login']}**")
            if st.session_state.user_info.get('rate_limit_remaining'):
                st.caption(f"API: {st.session_state.user_info['rate_limit_remaining']}/5000")
    
    with col3:
        if st.button("🚪 Logout"):
            st.session_state.authenticated = False
            st.session_state.github_token = ""
            st.session_state.user_info = None
            st.rerun()
    
    # Main tabs
    tab1, tab2, tab3 = st.tabs(["🔍 Analysis", "⚙️ Settings", "📖 Help"])
    
    with tab1:
        render_analysis_tab()
    
    with tab2:
        render_settings_tab()
    
    with tab3:
        render_help_tab()

def render_analysis_tab():
    """Render the analysis tab"""
    # Repository input
    col1, col2 = st.columns([3, 1])
    
    with col1:
        repo_url = st.text_input(
            "Repository URL",
            value=st.session_state.repo_url,
            placeholder="https://github.com/owner/repo",
            key="analysis_repo_input"
        )
    
    with col2:
        days_back = st.number_input(
            "Days to analyze",
            min_value=1,
            max_value=90,
            value=7,
            key="days_back"
        )
    
    # Advanced options
    with st.expander("⚙️ Advanced Options"):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            style = st.selectbox(
                "Output Style",
                ["professional", "technical", "marketing", "executive"],
                key="style"
            )
        
        with col2:
            include_drafts = st.checkbox("Include draft PRs", value=False)
        
        with col3:
            include_bots = st.checkbox("Include bot commits", value=False)
    
    # Quick access
    st.markdown("### 🎯 Quick Access")
    
    if st.session_state.github_token:
        # User's repositories
        from github_client import GitHubClient
        client = GitHubClient(token=st.session_state.github_token)
        
        with st.spinner("Loading your repositories..."):
            user_repos = client.get_user_repositories(limit=8)
        
        if user_repos:
            st.markdown("**Your Recent Repositories:**")
            cols = st.columns(4)
            for idx, repo in enumerate(user_repos[:8]):
                with cols[idx % 4]:
                    if st.button(
                        f"{'🔒' if repo['private'] else '📂'} {repo['name'][:15]}",
                        key=f"repo_{repo['full_name']}",
                        use_container_width=True,
                        help = f"{(repo.get('description') or '')[:50]}..."
                    ):
                        st.session_state.repo_url = repo['html_url']
                        st.rerun()
    
    # Popular repos
    st.markdown("**Popular Repositories:**")
    demo_repos = [
        ("⚛️ React", "https://github.com/facebook/react"),
        ("📦 Next.js", "https://github.com/vercel/next.js"),
        ("🤖 LangChain", "https://github.com/langchain-ai/langchain"),
        ("⚡ Vite", "https://github.com/vitejs/vite")
    ]
    
    cols = st.columns(4)
    for idx, (name, url) in enumerate(demo_repos):
        with cols[idx]:
            if st.button(name, key=f"demo_{idx}", use_container_width=True):
                st.session_state.repo_url = url
                st.rerun()
    
    # Analyze button
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button(
            "🚀 Generate Release Intelligence",
            type="primary",
            use_container_width=True,
            disabled=not repo_url
        ):
            analyze_repository(repo_url, days_back, style)
    
    # Results display
    if st.session_state.analysis_result:
        render_results()

def analyze_repository(repo_url, days_back, style):
    """Perform repository analysis"""
    from analyzer import ReleaseAnalyzer
    from github_client import GitHubClient
    
    # Check access first
    client = GitHubClient(token=st.session_state.github_token)
    
    try:
        owner, repo = client.parse_repo_url(repo_url)
    except ValueError as e:
        st.error(f"❌ Invalid repository URL: {e}")
        return
    
    if not client.can_access_repo(owner, repo):
        st.error("❌ Cannot access this repository")
        st.error("Please check:")
        st.error("• The repository URL is correct")
        st.error("• Your token has access (for private repos)")
        st.error("• The repository exists")
        return
    
    # Perform analysis
    analyzer = ReleaseAnalyzer(github_token=st.session_state.github_token)
    
    with st.spinner("🔍 Analyzing repository..."):
        progress = st.progress(0)
        
        progress.progress(20, "Fetching repository data...")
        analysis_result = analyzer.analyze_repository(repo_url, days_back, style)
        
        progress.progress(60, "Analyzing with AI...")
        
        if 'error' in analysis_result:
            st.error(f"❌ {analysis_result['error']}")
            progress.empty()
            return
        
        progress.progress(100, "Complete!")
        progress.empty()
        
        st.session_state.analysis_result = analysis_result
        st.success("✅ Analysis complete!")

def render_results():
    """Render analysis results"""
    from ui_components import UIComponents
    
    analysis = st.session_state.analysis_result
    ui = UIComponents()
    
    # Metrics
    ui.render_metrics(analysis)
    
    # Results tabs
    tabs = st.tabs([
        "📝 Release Notes",
        "⚠️ Breaking Changes",
        "🔒 Security",
        "📊 Statistics",
        "🔄 Migration Guide",
        "💾 Export"
    ])
    
    with tabs[0]:
        if 'release_notes' in analysis:
            ui.render_release_notes(
                analysis['release_notes'],
                analysis['repo_data']['repo_info'].get('full_name', 'repo')
            )
    
    with tabs[1]:
        if 'breaking_changes' in analysis:
            render_enhanced_breaking_changes(analysis['breaking_changes'])
    
    with tabs[2]:
        if 'security' in analysis:
            ui.render_security_bulletin(analysis['security'])
    
    with tabs[3]:
        if all(k in analysis for k in ['stats', 'change_categories', 'contributors']):
            ui.render_statistics(
                analysis['stats'],
                analysis['change_categories'],
                analysis['contributors']
            )
    
    with tabs[4]:
        if 'migration_guide' in analysis:
            ui.render_migration_guide(analysis['migration_guide'])
    
    with tabs[5]:
        render_export_options(analysis)

# In app.py, update the render_enhanced_breaking_changes function

def render_enhanced_breaking_changes(breaking_changes: Dict):
    """Enhanced breaking changes display with detailed insights"""
    
    if not breaking_changes or not breaking_changes.get('has_breaking'):
        st.success("✅ No breaking changes detected - Safe to deploy!")
        return
    
    # Get changes list
    changes = breaking_changes.get('changes', [])
    
    if not changes:
        st.warning("⚠️ Breaking changes detected but details unavailable. Please review commits manually.")
        return
    
    # Summary alert with gradient background
    count = breaking_changes.get('count', len(changes))
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #FF6B6B 0%, #FFE66D 100%); 
                padding: 1rem; border-radius: 10px; margin-bottom: 1rem;">
        <h3 style="color: white; margin: 0;">⚠️ {count} Breaking Change{'s' if count != 1 else ''} Detected</h3>
        <p style="color: white; margin: 0.5rem 0 0 0;">Review required before deployment</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Severity breakdown
    breakdown = breaking_changes.get('severity_breakdown', {})
    col1, col2, col3 = st.columns(3)
    
    with col1:
        critical = breakdown.get('critical', 0)
        st.metric("🔴 Critical", critical, 
                 delta="Immediate action" if critical > 0 else "None")
    
    with col2:
        major = breakdown.get('major', 0)
        st.metric("🟠 Major", major, 
                 delta="Plan migration" if major > 0 else "None")
    
    with col3:
        minor = breakdown.get('minor', 0)
        st.metric("🟡 Minor", minor, 
                 delta="Low impact" if minor > 0 else "None")
    
    # Filter options
    st.markdown("### 🔍 Filter Breaking Changes")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        severity_filter = st.multiselect(
            "Severity",
            options=["Critical", "Major", "Minor"],
            default=["Critical", "Major", "Minor"],
            key="severity_filter"
        )
    
    with col2:
        categories = list(set(c.get('category', 'Other') for c in changes))
        category_filter = st.multiselect(
            "Category",
            options=categories,
            default=categories,
            key="category_filter"
        )
    
    with col3:
        show_migration = st.checkbox("Show migration steps", value=True, key="show_migration")
    
    # Detailed breaking changes
    st.markdown("### 📋 Detailed Analysis")
    
    # Filter and display changes
    displayed_count = 0
    
    for idx, change in enumerate(changes):
        # Apply filters
        if change.get('severity') not in severity_filter:
            continue
        if change.get('category') not in category_filter:
            continue
        
        displayed_count += 1
        severity = change.get('severity', 'Major')
        
        # Color based on severity
        severity_colors = {
            'Critical': '#FF4444',
            'Major': '#FF8800',
            'Minor': '#FFBB33'
        }
        color = severity_colors.get(severity, '#888888')
        
        # Create expander for each breaking change
        with st.expander(
            f"{get_severity_icon(severity)} **{change.get('title', f'Breaking Change #{idx+1}')}**",
            expanded=(severity == 'Critical')
        ):
            # Severity and impact badges
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.markdown(f"""
                <span style="background: {color}; color: white; padding: 4px 12px; 
                           border-radius: 4px; font-size: 12px; font-weight: bold;">
                    {severity.upper()}
                </span>
                &nbsp;
                <span style="background: #4A90E2; color: white; padding: 4px 12px; 
                           border-radius: 4px; font-size: 12px;">
                    {change.get('category', 'Other')}
                </span>
                """, unsafe_allow_html=True)
            
            with col2:
                st.metric("Impact Score", f"{change.get('impact_score', 5)}/10")
            
            with col3:
                st.metric("Affected Users", f"{change.get('affected_users', 'Unknown')}")
            
            # Description
            st.markdown("#### 📝 Description")
            cleaned_desc = clean_description(change.get('description', ''))
            st.info(cleaned_desc)
            
            # Impact analysis
            st.markdown("#### 📊 Impact Analysis")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Affected Files", change.get('affected_files', 'Unknown'))
            
            with col2:
                st.metric("Migration Effort", change.get('migration_effort', 'Medium'))
            
            with col3:
                if change.get('source_url'):
                    st.markdown(f"[View Source →]({change['source_url']})")
            
            # Migration steps
            if show_migration and change.get('migration_steps'):
                st.markdown("#### 🔧 Migration Steps")
                
                steps = change.get('migration_steps', [])
                if steps:
                    for i, step in enumerate(steps, 1):
                        st.markdown(f"**{i}.** {step}")
                else:
                    st.markdown("_No specific migration steps available_")
            
            # Automated fix
            if change.get('auto_fix_available'):
                st.markdown("#### 🤖 Automated Fix Available")
                
                fix_script = change.get('auto_fix_script', '# Automated fix script not available')
                st.code(fix_script, language='bash')
                
                st.download_button(
                    label="📥 Download Fix Script",
                    data=fix_script,
                    file_name=f"fix_{idx+1}.sh",
                    mime="text/plain",
                    key=f"download_fix_{idx}"
                )
            
            # Related changes
            if change.get('related_changes'):
                st.markdown("#### 🔗 Related Changes")
                for related in change['related_changes'][:3]:
                    st.caption(f"• {related}")
    
    if displayed_count == 0:
        st.info("No breaking changes match the selected filters")

def get_severity_icon(severity: str) -> str:
    """Get icon for severity level"""
    icons = {
        'Critical': '🔴',
        'Major': '🟠',
        'Minor': '🟡',
        'Unknown': '⚪'
    }
    return icons.get(severity, '⚪')

def clean_description(description: str) -> str:
    """Clean HTML tags and format description text properly"""
    if not description:
        return 'No detailed description available'
    
    # Remove HTML tags
    description = re.sub(r'<[^>]+>', '', description)
    
    # Clean up extra whitespace
    description = re.sub(r'\s+', ' ', description)
    
    # Remove "Sourced from" links that may be incomplete
    description = re.sub(r'Sourced from.*$', '', description)
    
    return description.strip()

def render_export_options(analysis: Dict):
    """Render export options"""
    st.markdown("### 💾 Export Options")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        from utils import export_to_markdown
        markdown_content = export_to_markdown(analysis)
        st.download_button(
            label="📝 Download Markdown",
            data=markdown_content,
            file_name=f"release_notes_{datetime.now().strftime('%Y%m%d_%H%M')}.md",
            mime="text/markdown",
            use_container_width=True
        )
    
    with col2:
        json_content = json.dumps(analysis, indent=2)
        st.download_button(
            label="📋 Download JSON",
            data=json_content,
            file_name=f"analysis_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            mime="application/json",
            use_container_width=True
        )
    
    with col3:
        if st.button("📧 Email Report", use_container_width=True):
            st.info("Email feature coming soon!")

def render_settings_tab():
    """Render settings tab"""
    st.markdown("### ⚙️ Settings")
    
    # User preferences
    st.markdown("#### Preferences")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.selectbox("Default time range", ["7 days", "14 days", "30 days"])
        st.selectbox("Default style", ["professional", "technical", "marketing"])
    
    with col2:
        st.checkbox("Auto-detect breaking changes", value=True)
        st.checkbox("Include security analysis", value=True)
    
    # Token management
    st.markdown("#### Token Management")
    
    if st.session_state.github_token:
        st.success("✅ Token is active")
        if st.button("🔄 Refresh Token"):
            st.info("Enter new token in authentication page")
    else:
        st.warning("⚠️ No token configured")

def render_help_tab():
    """Render help tab"""
    st.markdown("""
    ### 📖 Documentation
    
    #### What is Release Intelligence Platform?
    An AI-powered tool that analyzes GitHub repositories to automatically generate:
    - Professional release notes
    - Breaking change detection with migration guides
    - Security bulletins
    - Repository statistics
    
    #### Features
    - **Smart Analysis**: AI understands context and impact
    - **Multi-format Export**: Markdown, JSON, Email
    - **Private Repo Support**: With proper authentication
    - **Real-time Processing**: Get results in seconds
    
    #### Support
    - GitHub: [github.com/release-intelligence](https://github.com)
    - Email: support@release-intelligence.ai
    """)

def main():
    """Main application entry point"""
    if not st.session_state.authenticated:
        render_authentication_page()
    else:
        render_analysis_page()

if __name__ == "__main__":
    main()