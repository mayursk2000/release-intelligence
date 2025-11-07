# 🚀 Release Intelligence Platform

AI-powered release notes generation and change analysis using Amazon Bedrock.

## Features

- 📝 **Automated Release Notes** - Generate professional release notes from commits and PRs
- ⚠️ **Breaking Change Detection** - Identify and analyze breaking changes with severity levels
- 🔒 **Security Analysis** - Detect security fixes and generate security bulletins
- 📊 **Smart Version Suggestions** - Semantic versioning based on change types
- 🔄 **Migration Guides** - Auto-generate migration guides for breaking changes
- 📈 **Analytics Dashboard** - Visualize repository activity and contributor statistics

## Quick Start

### Prerequisites

- Python 3.8+
- AWS Account with Bedrock access
- GitHub account (optional, for higher API limits)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd release-intelligence
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your credentials
```

4. Run the application:
```bash
streamlit run app.py
```

## Usage

1. Enter a GitHub repository URL
2. Select the time range to analyze
3. Click "Analyze"
4. View and export your release intelligence

## Architecture

- **Frontend**: Streamlit for rapid UI development
- **Backend**: Python with async processing
- **AI**: Amazon Bedrock (Claude) for intelligent analysis
- **Data Source**: GitHub API for repository data

## Demo Repositories

The platform includes pre-configured demo repositories:
- React
- Next.js
- TensorFlow
- VS Code
- Kubernetes

## Contributing

Pull requests are welcome! Please read our contributing guidelines first.

## License

MIT