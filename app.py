import streamlit as st
import json
from datetime import datetime
from analyzer import ReleaseAnalyzer
from ui_components import UIComponents
from utils import load_demo_repos, format_time_ago

# Initialize session state
if 'analysis_result' not in st.session_state:
    st.session_state.analysis_result = None
if 'repo_url' not in st.session_state:
    st.session_state.repo_url = ""

def main():
    # Setup UI
    ui = UIComponents()
    ui.render_header()
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        days_back = st.slider(
            "Days to analyze",
            min_value=1,
            max_value=30,
            value=7,
            help="Number of days to look back for changes"
        )
        
        style = st.selectbox(
            "Release notes style",
            ["professional", "technical", "marketing", "executive"],
            help="Choose the tone for generated release notes"
        )
        
        st.divider()
        
        st.header("🎯 Quick Demo")
        demo_repos = load_demo_repos()
        
        for repo in demo_repos:
            if st.button(repo['name'], key=f"demo_{repo['url']}"):
                st.session_state.repo_url = repo['url']
    
    # Main content area
    col1, col2 = st.columns([4, 1])
    
    with col1:
        repo_url = st.text_input(
            "GitHub Repository URL",
            value=st.session_state.repo_url,
            placeholder="https://github.com/owner/repo",
            help="Enter the full GitHub repository URL"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # Spacing
        analyze_button = st.button(
            "🚀 Analyze",
            type="primary",
            use_container_width=True
        )
    
    # Analysis execution
    if analyze_button and repo_url:
        analyzer = ReleaseAnalyzer()
        
        with st.spinner("🔍 Fetching repository data..."):
            progress_bar = st.progress(0)
            
            try:
                # Update progress
                progress_bar.progress(20, "Connecting to GitHub...")
                
                # Perform analysis
                analysis_result = analyzer.analyze_repository(repo_url, days_back)
                
                progress_bar.progress(50, "Analyzing with AI...")
                
                # Check for errors
                if 'error' in analysis_result:
                    st.error(f"❌ {analysis_result['error']}")
                    return
                
                progress_bar.progress(100, "Analysis complete!")
                
                # Store in session state
                st.session_state.analysis_result = analysis_result
                st.success("✅ Analysis completed successfully!")
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                return
            finally:
                progress_bar.empty()
    
    # Display results
    if st.session_state.analysis_result:
        analysis = st.session_state.analysis_result
        
        # Display metrics
        ui.render_metrics(analysis)
        
        # Create tabs for different sections
        tabs = st.tabs([
            "📝 Release Notes",
            "⚠️ Breaking Changes",
            "🔒 Security",
            "📊 Statistics",
            "🔄 Migration Guide",
            "📋 Raw Data"
        ])
        
        with tabs[0]:  # Release Notes
            if 'release_notes' in analysis:
                ui.render_release_notes(
                    analysis['release_notes'],
                    analysis['repo_data']['repo_info'].get('full_name', 'repo')
                )
        
        with tabs[1]:  # Breaking Changes
            if 'breaking_changes' in analysis:
                ui.render_breaking_changes(analysis['breaking_changes'])
        
        with tabs[2]:  # Security
            if 'security' in analysis:
                ui.render_security_bulletin(analysis['security'])
        
        with tabs[3]:  # Statistics
            if all(k in analysis for k in ['stats', 'change_categories', 'contributors']):
                ui.render_statistics(
                    analysis['stats'],
                    analysis['change_categories'],
                    analysis['contributors']
                )
        
        with tabs[4]:  # Migration Guide
            if 'migration_guide' in analysis:
                ui.render_migration_guide(analysis['migration_guide'])
        
        with tabs[5]:  # Raw Data
            st.json(analysis['repo_data']['stats'])
            
            with st.expander("View Full Analysis Data"):
                # Remove large data for display
                display_data = {k: v for k, v in analysis.items() 
                              if k not in ['repo_data']}
                st.json(display_data)

if __name__ == "__main__":
    main()