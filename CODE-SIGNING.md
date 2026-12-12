# Code signing policy

Only approved tagged releases should be signed. Configure a protected GitHub
environment named `windows-signing` with required reviewers and tag restrictions.
Use Azure Artifact Signing Public Trust and an OIDC federated identity scoped to
that environment, with Artifact Signing Certificate Profile Signer access.
Set repository variable STRATA_SIGN_WINDOWS=true to opt in; configure environment
secrets AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID. Set repository
variables AZURE_SIGNING_ENDPOINT, AZURE_SIGNING_ACCOUNT, AZURE_CERTIFICATE_PROFILE.
Never store private keys in Git. The workflow verifies Authenticode and timestamp
before repackaging. The actual certificate publisher is determined by verified
identity, not PE metadata. macOS packages are not Developer ID signed/notarized.
