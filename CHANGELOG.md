# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-27

### Added
- Initial public release
- Automatic lead qualification (FR / AR / DE) with Groq
- Telegram bot interface (/start, /process, /report)
- Reminder scheduling
- Human validation via Telegram
- SQLite lead tracking
- CSV import of sample leads
- GitHub Actions CI (pytest)
- LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY

### Changed
- N/A

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- Groq API key kept in `.env` (gitignored)
- Telegram bot token kept in `.env` (gitignored)