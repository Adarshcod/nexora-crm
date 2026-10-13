# Third-party software notice

Nexora CRM depends on third-party software. Those components are not owned or relicensed as Nexora proprietary code. Each component remains governed by the licence included with its package or upstream distribution.

## Authoritative inventories

- JavaScript direct and transitive versions: `frontend/package-lock.json`
- JavaScript direct dependencies: `frontend/package.json`
- Python pinned direct dependencies: `backend/requirements.txt`
- Container base images: `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`

Major dependency families include Next.js, React, Tailwind CSS, Radix UI/shadcn-related packages, Axios, TanStack Query, Django, Django REST Framework, Celery, Redis clients, PostgreSQL drivers, cryptography, Stripe SDK, Sentry SDK, boto3 and related packages.

External services—including Meta, Stripe, Resend, Twilio, Google, Microsoft, Sentry and S3-compatible providers—are governed by separate service terms and are not conveyed by a source-code transaction.

## Distribution obligations

Before each commercial release or transfer:

1. Produce a complete software bill of materials from the exact build/lockfiles.
2. Collect the exact licence text and copyright notices shipped with every direct/transitive dependency and base image.
3. Have counsel review copyleft, source-offer, attribution, patent and trademark conditions.
4. Include required notices with the distributed product.
5. Do not remove upstream notices.
6. Repeat the review whenever dependencies or container images change.

Suggested machine-readable inventory commands (review tools before installing them):

```bash
cd frontend
npm ls --all --json > npm-dependency-tree.json

cd ../backend
python -m pip freeze > python-resolved-dependencies.txt
```

For a production transaction, generate CycloneDX or SPDX SBOMs in CI using an approved, pinned scanner and attach them to the sale schedule. This notice is not a substitute for those generated reports or for legal review.

## Seller-created versus third-party material

The proprietary notice applies only to original material the seller actually owns. Package names, provider names, logos and trademarks belong to their respective owners. No endorsement is implied.
