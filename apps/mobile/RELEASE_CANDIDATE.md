# MOB-012 Android release candidate

This document defines the owner-test Android build for the BIT Mesra public-information modernization prototype.

## Build identity

- Release candidate: `MOB-014-V2-VIBRANT`
- Owner-test APK architecture: `arm64-v8a` (modern physical Android phones)
- App name: `BIT Mesra Modernization Prototype`
- Android package: `com.deveshwarnaskar.bitmesraprototype.v2`
- Version name: `0.1.0`
- Version code: `1`
- Public-content mode: reviewed normalized snapshot v2
- Source snapshot SHA-256: `77ddf8792d68ed1ca78460fbb88b3bbdac66b73ec4eef551a9504f36f78d574b`

## What is included

The APK contains the public mobile experience already validated through MOB-011:

- home and public navigation;
- academics, departments, and programmes;
- public people/directory records;
- notices, news, events, and public documents;
- research, admissions, placements, campus-life, and campus landing pages;
- repository-wide public search;
- the 3,883 reviewed normalized public entities;
- safe external links;
- a prominent Student Login / ERP handoff.

## ERP boundary

The app does **not** implement the inside of the BIT ERP system.

The Student Login / ERP action opens the official external portal:

`https://erpportal.bitmesra.ac.in/`

No ERP password, session cookie, student record, private API, authenticated scraping, or copied login form is handled by the prototype. Native ERP screens require a later authorized integration with an official backend/API/SSO contract from BIT.

## Android build and signing

The GitHub workflow `.github/workflows/mobile-android-rc.yml` performs a clean Expo Android prebuild and compiles a release APK on a GitHub-hosted Android runner.

The generated Expo native project currently signs the release variant with the generated **debug keystore**. That makes the APK installable for project-owner testing. It is **not** Play Store production signing and must not be represented as an official store release.

The workflow records:

- APK SHA-256;
- Android package/version metadata;
- APK signer verification;
- source Git commit;
- source snapshot SHA-256.

## Permission boundary

The Expo configuration explicitly blocks storage, overlay, and vibration permissions that are not required by this public-information prototype.

The RC workflow requires the generated source manifest to actively request only:

- `android.permission.INTERNET`

The final merged APK is additionally allowed the package-scoped AndroidX receiver permission:

- `com.deveshwarnaskar.bitmesraprototype.v2.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`

That second entry is an app-defined receiver-isolation permission, not a protected device capability. The verifier rejects any other effective APK permission.

This is a build-time release guard.

## Installing on an Android phone

After a successful `Mobile Android Release Candidate` GitHub Actions run:

1. Download the `bit-mesra-mobile-V2-VIBRANT-arm64-v8a` artifact.
2. Extract the ZIP.
3. Copy the `.apk` to the Android phone.
4. Open the APK from the phone's file manager.
5. Android may ask you to allow installation from that file-manager/browser source; enable it only for the test install.
6. Install the prototype.
7. Verify the app title and unofficial-prototype disclosure before testing.

If an older prototype APK with the same package but a different signing key is installed, uninstall the older test build first.

The RC APK is intentionally ARM64-only to keep the owner-test native build bounded and fast. It is intended for a modern physical Android phone; x86/x86_64 emulators and legacy 32-bit ARM devices require a separate build variant.

## Owner-test checklist

Validate on at least one physical Android device:

- cold start succeeds;
- home renders without a crash;
- navigation opens all public sections;
- academics and directory display real normalized content;
- notices/news/events load;
- About/Admissions/Placements/Campus Life/Campuses render source-backed pages;
- Search returns public results;
- back navigation works;
- rotation/orientation behavior matches the portrait configuration;
- external public links open in the system handler;
- Student Login / ERP opens the official ERP portal in the system browser;
- the app never asks for ERP credentials;
- no unexpected Android permission prompt appears;
- offline state is understandable when network access is unavailable.

## Not included in MOB-012

This release candidate does not include:

- Play Store publication;
- official BIT signing keys or store ownership;
- ERP backend integration;
- student/staff authentication;
- push notifications;
- analytics/telemetry;
- a managed backend;
- production APIs requiring BIT authorization.

Those remain post-authorization work.

## V5 Photo Aura owner preview

MOB-017-V5-PHOTO-AURA is a separate arm64-v8a app from the V2 source. The photo-led gradients continue the campus, auditorium and illustrative research image colours into the typography and content. It is a public-information prototype. The APK uses a debug keystore for owner testing, not Play Store production signing.
