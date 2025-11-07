import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import json

class UIComponents:
    
    @staticmethod
    def render_header():
        """Render application header"""
        st.set_page_config(
            page_title="Release Intelligence Platform",
            page_icon="🚀",
            layout="wide"
        )
        
        # Custom CSS
        st.markdown("""
        <style>
        .main { padding-top: 0rem; }
        .stMetric { background-color: #f0f2f6; padding: 10px; border-radius: 5px; }
        .success-box { background-color: #d4edda; padding: 10px; border-radius: 5px; }
        .warning-box { background-color: #fff3cd; padding: 10px; border-radius: 5px; }
        .danger-box { background-color: #f8d7da; padding: 10px; border-radius: 5px; }
        </style>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 3, 1])
        with col2:
            st.title("🚀 Release Intelligence Platform")
            st.caption("AI-Powered Release Notes & Change Analysis")
    
    @staticmethod
    def render_metrics(analysis: dict):
        """Render key metrics dashboard"""
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            version = analysis.get('version', {})
            st.metric(
                "Version",
                version.get('suggested', 'N/A'),
                delta=f"↑ {version.get('bump_type', 'patch')}"
            )
        
        with col2:
            breaking = analysis.get('breaking_changes', {})
            count = breaking.get('count', 0)
            st.metric(
                "Breaking Changes",
                count,
                delta="Critical" if count > 0 else "Safe",
                delta_color="inverse" if count > 0 else "normal"
            )
        
        with col3:
            security = analysis.get('security', {})
            sec_count = security.get('count', 0)
            st.metric(
                "Security Fixes",
                sec_count,
                delta=f"↑ {sec_count}" if sec_count > 0 else "None"
            )
        
        with col4:
            stats = analysis.get('stats', {})
            st.metric(
                "Code Churn",
                f"{stats.get('code_churn', 0):,}",
                delta="lines"
            )
        
        with col5:
            st.metric(
                "Contributors",
                stats.get('contributors', 0),
                delta="active"
            )
    
    @staticmethod
    def render_release_notes(release_notes: str, repo_name: str):
        """Render release notes with formatting options"""
        
        st.markdown("### 📝 Generated Release Notes")
        
        col1, col2 = st.columns([4, 1])
        
        with col1:
            # Display release notes in an editable text area
            edited_notes = st.text_area(
                "Edit release notes:",
                release_notes,
                height=400,
                key="release_notes_editor"
            )
        
        with col2:
            st.markdown("#### Export Options")
            
            # Download button
            st.download_button(
                label="📥 Download Markdown",
                data=edited_notes,
                file_name=f"release_notes_{repo_name.replace('/', '_')}_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )
            
            # Copy button
            if st.button("📋 Copy to Clipboard"):
                st.write("Notes copied!")
                st.session_state['clipboard'] = edited_notes
    
    @staticmethod
    def render_breaking_changes(breaking_changes: dict):
        """Render breaking changes analysis"""
        
        if not breaking_changes.get('has_breaking'):
            st.success("✅ No breaking changes detected")
            return
        
        st.warning(f"⚠️ {breaking_changes.get('count', 0)} breaking changes detected")
        
        changes = breaking_changes.get('changes', [])
        
        for i, change in enumerate(changes):
            severity_color = {
                'Critical': '🔴',
                'Major': '🟠',
                'Minor': '🟡'
            }.get(change.get('severity', 'Minor'), '⚪')
            
            with st.expander(f"{severity_color} {change.get('title', 'Breaking Change')}"):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"**Description:** {change.get('description', 'N/A')}")
                    st.markdown(f"**Affected Users:** {change.get('affected_users', 'Unknown')}")
                    st.markdown(f"**Migration Path:** {change.get('migration', 'See migration guide')}")
                
                with col2:
                    st.metric("Severity", change.get('severity', 'Unknown'))
    
    @staticmethod
    def render_security_bulletin(security: dict):
        """Render security bulletin"""
        
        if not security.get('has_security_fixes'):
            st.info("ℹ️ No security updates in this release")
            return
        
        severity_color = {
            'Critical': 'danger',
            'High': 'warning',
            'Medium': 'info',
            'Low': 'success'
        }.get(security.get('severity', 'Medium'), 'info')
        
        st.markdown(f"""
        <div class="{severity_color}-box">
        <h4>🔒 Security Bulletin</h4>
        <p><strong>Severity:</strong> {security.get('severity', 'Unknown')}</p>
        <p><strong>Update Urgency:</strong> {security.get('update_urgency', 'Medium')}</p>
        <p><strong>Fixes:</strong> {security.get('count', 0)} security issues addressed</p>
        </div>
        """, unsafe_allow_html=True)
        
        if security.get('bulletin'):
            st.markdown(security['bulletin'])
    
    @staticmethod
    def render_statistics(stats: dict, categories: dict, contributors: list):
        """Render statistics and charts"""
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Change categories pie chart
            if categories:
                fig = px.pie(
                    values=list(categories.values()),
                    names=[k.title() for k in categories.keys()],
                    title="Change Distribution",
                    hole=0.4
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Top contributors bar chart
            if contributors:
                fig = px.bar(
                    x=[c['commits'] for c in contributors[:5]],
                    y=[c['name'] for c in contributors[:5]],
                    orientation='h',
                    title="Top Contributors",
                    labels={'x': 'Commits', 'y': 'Contributor'}
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Statistics summary
        st.markdown("### 📊 Repository Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Commits/Day", stats.get('commits_per_day', 0))
        
        with col2:
            st.metric("Avg PR Size", f"{stats.get('avg_pr_size', 0)} lines")
        
        with col3:
            st.metric("Code Additions", f"+{stats.get('code_additions', 0):,}")
        
        with col4:
            st.metric("Code Deletions", f"-{stats.get('code_deletions', 0):,}")
    
    @staticmethod
    def render_migration_guide(migration_guide: str):
        """Render migration guide"""
        
        if not migration_guide:
            st.info("No migration guide needed - no breaking changes detected")
            return
        
        st.markdown("### 🔄 Migration Guide")
        
        # Display in a code-friendly format
        st.markdown(migration_guide)
        
        # Download button for migration guide
        st.download_button(
            label="📥 Download Migration Guide",
            data=migration_guide,
            file_name=f"migration_guide_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )