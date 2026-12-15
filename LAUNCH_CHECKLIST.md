# SignalForge Kit — External Launch Checklist

## 1. Publish to Public GitHub Repository
```bash
gh repo create signalforge-kit --public --source=. --remote=origin --push
```

## 2. Publish to PyPI
```bash
python -m pip install build twine
python -m build
twine upload dist/*
```

## 3. Enable GitHub Pages
- Repository Settings -> Pages -> Source: `main` branch, `/docs` folder -> live Signal Desk docs site!
