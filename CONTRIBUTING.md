# Contributing to Lashary FBMarketSuite

Thank you for your interest in contributing to **Lashary FBMarketSuite (OmniSeller)** by **LASHARY SOFTWARES (Abdul Mueed Lashary)**!

## Getting Started

1. Fork the repository and clone your fork:
   ```powershell
   git clone https://github.com/<your-username>/Lashary_FBMarketSuite.git
   cd Lashary_FBMarketSuite
   ```
2. Set up the Python environment and Flutter frontend (see [README.md](README.md#local-setup)).
3. Copy `.env.example` to `.env` and fill in your own Firebase/API configuration.

## Submitting Changes

1. Create a feature branch:
   ```powershell
   git checkout -b feat/your-feature-name
   ```
2. Run the test suite before committing:
   ```powershell
   python -m pytest
   Push-Location flutter_frontend; flutter analyze; flutter test; Pop-Location
   ```
3. Commit with clear messages and open a Pull Request against `main`.

## Code of Conduct

Be respectful, constructive, and keep all contributions free of hardcoded secrets or personal credentials.
