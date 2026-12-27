# OmniSeller 2.0.1

OmniSeller is proprietary software owned by Abdul Mueed Lashary and Aswad Ammar Lashary.

## Install and update

- Run the x64 setup EXE on a new machine.
- Use the x64 update EXE to replace the binaries in an existing OmniSeller installation. It requires an existing installation and uses the same Windows installer identity.
- Customer data is stored under the Windows user's local application data directory. The updater replaces application binaries.
- Video export requires a compatible FFmpeg installation available on PATH. Installers built with the 2.0.1 spec leave FFmpeg distribution to its provider.

## Verified locally

A synthetic test used 150 profiles with active restrictions and a 500,000-line support log. Median over nine timed calls on the same Windows host, excluding one warm-up call.

| Operation | Before | After |
| --- | ---: | ---: |
| Build accounts snapshot with active restrictions | 58.40 ms | 3.32 ms |
| Read and redact 250 support log lines | 115.71 ms | 3.05 ms |

These timings describe the workloads measured. Marketplace response times depend on the external site.

## Hardening

Backup file access is restricted to the backup directory and backup exports include only allowlisted settings. Existing unprotected licensing profiles refresh from Firebase before paid access. Windows DPAPI protects new profile cache records and the offline entitlement grace period is capped at 24 hours. The Firestore rules require authenticated crash submissions. Local crash capture is available before sign-in.

Credential fallbacks were removed from the sidecar. The issuing accounts need credential rotation because earlier Git objects can still contain the old values. A source-only private GitHub transfer needs a confirmed destination and a plan for the historical oversized Git blobs. Owner spellings in release metadata are based on the owner's instructions. Historical Git author metadata is preserved.

Public deployment, clean-machine release verification, and live customer activation depend on the deployment and test environment. Customer distribution should use the full installer or update EXE and exclude source and credentials.
