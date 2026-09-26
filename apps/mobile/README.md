# BIT Mesra Modernization — Mobile Prototype

MOB-001 establishes the Expo/React Native application foundation for the
public-information modernization project.

## Status

- Expo SDK 57
- React Native
- strict TypeScript
- ESLint
- deterministic Node foundation tests
- Expo Go-compatible foundation (no custom native module is required by MOB-001)
- no production credentials
- no private/student/staff system integration
- synthetic/prototype content only

The app is intentionally labelled **unofficial**. It will consume the same
reviewed normalized public-content source of truth as the web application;
there is no independent mobile crawler and no manually duplicated institutional
content.

## Local verification

```bash
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm test
pnpm config:check
```

To start the development server:

```bash
pnpm start
```

Then open the project with Expo Go where compatible. Native development builds
and the testable Android APK are tracked by later MOB tickets.
