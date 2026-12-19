# Project context

Status as of 2026-12-19: the foundation milestone (weeks 1 to 2 of the roadmap in
[BLUEPRINT.md](BLUEPRINT.md)) is built and runs against a simulated target. Nothing has been
tested against CQuence itself.

## Goal

Validate CQuence Loop, HARMAN's browser-based toolchain, with one test suite that runs
unchanged on virtual targets and on real devices.

## Decisions

- Python with pytest and httpx. Playwright will be added with the first UI test.
- Work goes on `project-import`; `main` is the default branch.
- Passwords and tokens are not committed.
- The `virtual` and `real` targets stop with an error until their adapters exist, so that a
  simulated run cannot be mistaken for a product result.
- A test's requirements live in its spec only, not also in pytest markers as the blueprint
  shows. This avoids two copies that can disagree.

## What is known about the platform

Seen on 2026-12-19 from the public pages, without signing in:

- The product is at `https://loop.harman.com`, with its dashboard under `/dashboard/`.
- The dashboard script has the same names as the open-source Eclipse Che dashboard
  (`accept-factory-link.js`, DevWorkspace, pod and log channels).
- Login is OpenID Connect through `https://auth.loop.harman.com`, realm `che`. The browser
  flow uses an authorization code and a session cookie.

Inferred, not confirmed: the product is built on Eclipse Che, so a "session" is probably a Che
DevWorkspace (a Kubernetes resource), not a `/sessions` REST resource as the placeholder
client assumes. Virtual targets, images and the device farm are probably HARMAN additions that
the public Che documentation does not cover.

## Blocked: needed from HARMAN

1. CQuence API: which environment tests may use (`loop.harman.com` may be production), how
   automated tests should sign in, and the calls for starting a workspace and a virtual target.
   `src/cqtf/clients/api/sessions.py` holds placeholders.
2. Image store: how to list images, the version format, and the channel names.
3. Capabilities: how an image or target reports what it supports.
4. Device farm API: reserve, flash and release.
5. A test account, and permission to run automated tests with it.

## Assumptions to confirm

- Story `CQL-123` and its two specs are examples. They need real stories and QA approval.
- The images and capabilities in `src/cqtf/targets/fake.py` are invented.

## Next steps

- [ ] Get the answers above and permission to store this material on GitHub.
- [ ] Add `VirtualTarget` and its image registry, then a `smoke-virtual` CI job.
- [ ] Replace the example specs with the first 20 from real stories.
- [ ] Add page objects and UI tests, then `DeviceFarmTarget` and nightly runs.
- [ ] Add the launcher, Allure and compliance reports, performance and security layers.
- [ ] Protect `main`: one review, and the checks `lint`, `unit` and `smoke-fake`.
