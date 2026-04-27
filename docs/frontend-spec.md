# Job Application Tracker Frontend

A frontend portfolio project for the Job Application Tracker: a responsive web app for viewing applications, updating statuses, managing reminders, and keeping the job-search workflow usable day to day. The goal is not to fake a startup dashboard. The goal is to build a clean, realistic frontend that feels good to use and gives you concrete UI and state-management decisions to talk about in interviews.

---

## Why this project

The backend API proves you can model data and design endpoints. The frontend proves you can turn that system into a usable product.

This is a strong frontend project because it exercises the parts of UI work that actually matter:

1. **Real information density.** Lists, filters, detail views, status updates, forms, and reminders all compete for space.
2. **State with consequences.** When status changes, the UI has to update the current record, refresh related history, and keep filters and counts in sync.
3. **UX judgment.** A job tracker is only useful if it stays quick to scan and easy to update.

The target is a serious new-grad frontend project: not tutorial-level, not overproduced, and not pretending to be a multi-team product.

---

## Project scope

Split the project into three levels so the app actually ships:

1. **Core Portfolio Version** — the resume-ready version you finish first.
2. **Optional v1 Enhancements** — improvements once the core workflow feels solid.
3. **Future Improvements** — ideas you can mention, not features you imply are built.

If the core app is not responsive, stable, and pleasant to use, adding animation, charts, or drag-and-drop is a distraction.

---

## Core Portfolio Version

This is the version worth showing on GitHub and walking through in an interview. It should include:

- Application list page with search and basic filters
- Application detail page with status, notes, events, and reminders
- Company list and company detail pages
- Create and edit flows for companies, applications, events, and reminders
- Status update UI that also exposes visible status history
- Responsive layout that works well on laptop and mobile widths
- Loading, empty, and error states for all main screens
- Form validation with useful inline feedback
- Basic auth handling only if the backend requires it
- Clean navigation, readable typography, and consistent spacing
- A short README with setup steps and screenshots

The core UI should feel complete enough that someone could actually track a job search in it for a few weeks.

---

## Optional v1 Enhancements

Add these only after the core flow is stable:

- Contacts UI if the backend exposes contacts
- Saved filter presets
- Kanban-style board grouped by status
- Optimistic updates for common status changes
- Toast notifications for create/update/delete actions
- Dark mode
- Keyboard shortcuts for frequent actions
- Better table sorting and pagination controls
- Deployment to Vercel, Netlify, or Cloudflare Pages

---

## Future Improvements

Keep these out of the main build unless you actually need them:

- Calendar view for interviews and reminders
- Analytics dashboard with funnel charts
- Browser extension for capturing job postings
- Offline support
- Real-time collaboration
- AI-assisted note summaries or resume matching

These ideas are fine as future work, but they should not be part of the pitch for a focused frontend portfolio project.

---

## Recommended tech stack

### Primary: React + TypeScript + Vite

- **React 19** with TypeScript
- **Vite** for fast local development
- **React Router** for page routing
- **TanStack Query** for server state, caching, and mutations
- **React Hook Form** with **Zod** for forms and validation
- **Tailwind CSS** or plain CSS modules for styling
- **Vitest** + **Testing Library** for component tests
- **Playwright** for one or two high-value end-to-end flows

This stack is realistic, common, and easy to defend in interviews without sounding trend-chasing.

### Alternative: Next.js

Use Next.js only if you already want file-based routing or server rendering practice. For this project, Vite is usually the simpler and more honest choice.

---

## Product shape

The app should have a clear center of gravity: applications.

Recommended top-level pages:

- `/applications` — primary list view
- `/applications/:id` — application detail
- `/companies` — company list
- `/companies/:id` — company detail
- `/applications/new` and `/companies/new`
- `/settings` only if auth or API configuration actually exists

Do not build a marketing landing page unless you specifically want one. The project is the app itself.

---

## UI structure

### Application list

This is the most important screen in the app.

It should show:

- role title
- company name
- current status
- applied date
- next reminder or upcoming event if available
- source

Core interactions:

- search by company or role title
- filter by status
- sort by applied date or updated time
- click into detail
- quick-create application button

Use cards on narrow screens and a compact table or stacked rows on wider screens. The list should be easy to scan in under ten seconds.

### Application detail

This screen should answer: what is happening with this application, and what do I need to do next?

Include:

- header with role, company, current status
- notes or summary block
- status history timeline
- events section
- reminders section
- edit actions

Put the most important information above the fold. Do not make the user dig through tabs just to see the current status and next action.

### Company screens

Company pages should stay lighter than application pages. Their job is to show:

- company metadata
- related applications
- optional notes
- optional contacts if that feature exists

If company pages become more complex than application pages, the project is drifting.

---

## State management

Use a simple split:

- **Server state** in TanStack Query
- **Form state** in React Hook Form
- **Local UI state** with React state

Do not add Redux, Zustand, XState, or a custom event bus in the core version unless there is a real problem they solve.

Good frontend judgment here is mostly about restraint:

- cache list and detail queries
- invalidate only what changed
- keep mutation side effects understandable
- avoid duplicating API data into custom client stores

---

## API integration

The frontend should match the backend's shape without leaking backend weirdness directly into the UI.

Recommended structure:

- `lib/api-client.ts` for the shared fetch wrapper
- `features/applications/api.ts`
- `features/companies/api.ts`
- `features/reminders/api.ts`

The fetch wrapper should handle:

- base URL from environment variables
- JSON parsing
- non-2xx error handling
- optional auth headers if enabled

Keep transformations near the feature that uses them. Do not build a huge generic SDK for a project this size.

---

## Component architecture

Organize by feature, not by microscopic component type.

Recommended shape:

```text
src/
├── app/
│   ├── router.tsx
│   ├── providers.tsx
│   └── main.tsx
├── components/
│   ├── ui/
│   ├── layout/
│   └── feedback/
├── features/
│   ├── applications/
│   ├── companies/
│   ├── events/
│   └── reminders/
├── lib/
│   ├── api-client.ts
│   ├── utils.ts
│   └── env.ts
└── styles/
```

Within each feature, keep the usual pieces close together:

- query functions
- types
- forms
- page components
- smaller presentational components

Do not create a hundred shared components just to avoid writing two similar panels.

---

## Visual direction

Aim for something clean and intentional, not generic admin-template energy.

Good defaults for this project:

- neutral base colors with one strong accent
- clear status colors used sparingly
- strong spacing and hierarchy
- readable font pair with more personality than a default system stack
- subtle motion for page and panel transitions, not constant animation

Avoid:

- fake financial-dashboard complexity
- oversized KPI cards with meaningless metrics
- excessive charting in the core version
- glossy startup-marketing styling inside a utility app

---

## Forms and validation

Forms are one of the places this project can stand out.

Requirements:

- validate required fields before submit
- display field-level errors inline
- keep labels and helper text clear
- preserve user input on failed submits
- show pending state during mutations

High-value forms:

- create application
- edit application
- add event
- add reminder
- create company

Use modals only for short actions. If a form has more than a few fields, prefer a dedicated page or panel.

---

## Loading, error, and empty states

This is part of the project, not polish.

Every major screen should have:

- loading skeleton or placeholder
- empty state with clear next action
- useful error state with retry

Examples:

- no applications yet
- no reminders due
- failed to load company
- no matching results after filters

An app that only looks good with seeded data feels unfinished in interviews.

---

## Authentication handling

Only build this if the backend actually requires it.

If auth exists:

- store the token or API key in a simple, explainable way
- guard authenticated pages
- show a clean unauthorized state
- keep the login flow minimal

Do not build signup, forgot-password, email verification, or role management for a single-user portfolio app.

---

## Setup

```bash
npm create vite@latest job-tracker-frontend -- --template react-ts
cd job-tracker-frontend
npm install
cp .env.example .env
npm run dev
```

Environment variables should include:

- `VITE_API_BASE_URL`
- `VITE_API_KEY` if the backend uses static-key auth

The README should tell someone exactly how to point the frontend at a local backend.

---

## Build order

### Stage 1 — App shell

- routing works
- base layout exists
- API client is configured
- environment variables are wired

### Stage 2 — Applications list

- list page loads real data
- search and status filter work
- loading, empty, and error states exist

### Stage 3 — Application detail

- detail page loads application data
- status history renders clearly
- events and reminders are visible

### Stage 4 — Create and edit flows

- create application works
- edit application works
- create reminder and event flows work
- inline validation is in place

### Stage 5 — Companies

- company list and detail pages work
- related applications are visible
- create and edit company flows work

### Stage 6 — Responsive pass

- core screens work on mobile and desktop
- navigation remains usable at narrow widths
- list/detail layouts adapt cleanly

### Stage 7 — Polish

- feedback states are consistent
- README includes screenshots and setup steps
- optional auth is integrated if needed
- app feels coherent enough to demo live

---

## Testing strategy

Keep the test plan practical.

Prioritize:

- component tests for forms, filters, and error handling
- one or two integration-style tests around mutations
- one end-to-end happy path with Playwright

Examples worth testing:

- application list renders fetched data
- status filter changes visible rows
- create-application form validates and submits
- failed API request shows retryable error state

Do not try to snapshot every page. Test behavior, not markup volume.

---

## Deployment

Deployment is optional but useful.

Good options:

- **Vercel**
- **Netlify**
- **Cloudflare Pages**

If you deploy it:

- point it at a stable backend URL
- document the environment variables
- make sure empty states still look sane without seeded demo data

If you keep it local-only, state that clearly in the README.

---

## What to talk about in interviews

Lead with decisions, not libraries.

Good talking points:

- why the applications list is the primary screen
- how you balanced dense information with readability
- why you used TanStack Query instead of manual fetch state
- how status changes refresh related UI without a full page reload
- where you kept things simple instead of over-abstracting
- what you would improve on a second pass

Concrete second-pass examples:

- "I started with simple list filters and would add saved presets only if I used the same searches repeatedly."
- "I kept company pages lightweight because applications are the real center of the workflow."
- "I used route-level pages and feature folders instead of a large shared component system because the app was still small."
- "If the backend auth became mandatory, I would tighten the unauthorized flow and add a clearer login screen."

That framing sounds stronger than trying to make the project seem bigger than it is.

---

## Resume bullet examples

Adapt these to match what you actually built:

- Built a React and TypeScript frontend for tracking job applications, reminders, and interview events against a REST API.
- Designed responsive list and detail views with reusable form flows, inline validation, and clear loading, error, and empty states.
- Integrated server state with TanStack Query and structured the app by feature to keep UI logic and API interactions maintainable.
- Documented setup, environment configuration, and local development workflow for a portfolio-ready frontend project.

Only mention deployment, auth, dark mode, contacts, or other optional features if they are actually present.
