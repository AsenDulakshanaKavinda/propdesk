# PropDesk Frontend — API Requests Reference

This document lists **every HTTP request the frontend makes**, where it is made,
what data is sent, what response the code expects, and any backend mismatches or
gotchas worth knowing.

> Source of truth: `frontend/src` and `server/src/server/app/routes`.

---

## 1. How the API layer works

File: `frontend/src/lib/api.js`

```js
const BASE = import.meta.env.VITE_API_URL ?? '/api'
```

| Detail | Behaviour |
| --- | --- |
| Base URL | `VITE_API_URL` from `frontend/.env` = `http://localhost:8050`. If unset, falls back to `/api` (Vite proxy in `vite.config.js` rewrites `/api` → `http://localhost:8050`). **With the current `.env`, requests go straight to `http://localhost:8050` and the `/api` prefix is NOT added.** |
| Headers | Always `Content-Type: application/json`. If `localStorage.token` exists, also sends `Authorization: Bearer <token>`. |
| Body | The `body` option is JSON-stringified automatically. |
| 204 | Returns `null`. |
| 401 | If a token was present: removes `token` from `localStorage` and redirects to `/login`, then the call still throws. |
| Error format | Reads FastAPI `detail`. If it is an array of validation errors, formats as `field: message` joined by `. `. Otherwise uses the string `detail`. Fallback: `Request failed (<status>)`. Throws an `Error` with that message. |

Helper: `frontend/src/lib/useApi.js` — `useApi(path)` performs a **GET** on mount (and whenever
`path` changes) and returns `{ data, error, loading, reload }`. `data` is the **raw parsed JSON
response** (pages read the payload from `res.data`).

---

## 2. Request index

| # | Method | Path | Called from | Auth |
| --- | --- | --- | --- | --- |
| 1 | POST | `/auth/v1/login` | `src/context/AuthContext.jsx:19` | No |
| 2 | GET | `/auth/v1/me` | `src/context/AuthContext.jsx:12` | Yes (Bearer) |
| 3 | POST | `/auth/v1/create-register-request` | `src/pages/auth/Register.jsx:29` | No |
| 4 | GET | `/admin/v1/overview/stats` | `src/pages/admin/Overview.jsx:16` | Yes (admin) |
| 5 | GET | `/admin/v1/work-orders?approval_status=pending_approval` | `src/pages/admin/Overview.jsx:18` | Yes (admin) |
| 6 | POST | `/admin/v1/work-orders/{order_id}/approve` | `src/pages/admin/Overview.jsx:34` | Yes (admin) |
| 7 | POST | `/tenant/v1/report-issue` | `src/pages/user/ReportIssue.jsx:26` | Yes (tenant) |
| 8 | GET | `/tenant/v1/my-tickets` | `src/pages/user/MyTickets.jsx:12` | Yes (tenant) |
| 9 | GET | `/admin/v1/register-requests` | `src/pages/admin/AccessRequests.jsx:16` | Yes (admin) |
| 10 | PATCH | `/admin/v1/register-request/disposition` | `src/pages/admin/AccessRequests.jsx:51` | Yes (admin) |
| 11 | GET | `/admin/v1/contractors` | `src/pages/admin/Contractors.jsx:8` | Yes (admin) |

Sign-out is **client-side only** — `logout()` in `AuthContext.jsx` just deletes the token from
`localStorage`; there is no logout request.

---

## 3. Request details

### 3.1 POST `/auth/v1/login` — sign in

- **File:** `src/context/AuthContext.jsx:19` (the `login(email, password)` helper), called from
  `src/pages/auth/Login.jsx` (`submit` handler at line 24).
- **Auth:** none.
- **Purpose:** validate credentials, receive a JWT, and store the signed-in user.

**Request body**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `email` | string | yes | Taken from the email input. |
| `password` | string | yes | Taken from the password input. |

```json
{ "email": "jordan.m@example.com", "password": "secret123" }
```

**Expected response** (200)

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": {
    "user_id": "U-001",
    "name": "Jordan Miller",
    "email": "jordan.m@example.com",
    "role": "tenant",
    "property": "Apex Towers",
    "unit": "4B"
  }
}
```

**What the frontend does with it**

- Saves `data.access_token` to `localStorage` under the key `token`.
- Calls `setUser(data.user)`; `Login.jsx` then navigates to `/admin` if
  `user.role === 'admin'`, otherwise `/app`.

**Errors**

| Status | When | Frontend shows |
| --- | --- | --- |
| 400 | Invalid credentials / validation | `detail` message under the form |
| 422 | Missing/invalid fields | formatted Pydantic errors |

---

### 3.2 GET `/auth/v1/me` — restore session on page load

- **File:** `src/context/AuthContext.jsx:12` (inside `AuthProvider`'s `useEffect`).
- **Auth:** `Authorization: Bearer <token>`.
- **Purpose:** on every refresh, if a token exists in `localStorage`, fetch the current user
  profile. If this fails, the token is removed and the user is treated as logged out.

**Request data:** none (only the auth header).

**Expected response** (200) — user profile object (not wrapped in `data`)

```json
{
  "user_id": "U-001",
  "name": "Jordan Miller",
  "email": "jordan.m@example.com",
  "status": "active",
  "role": "tenant",
  "property": "Apex Towers",
  "unit": "4B",
  "permissions": "tenant"
}
```

**Notes**

- `setUser` receives the whole object as `user`. Pages use `user.name`, `user.email`,
  `user.role`, `user.property`, `user.unit`.
- While the call is in flight, `AuthProvider` renders `null` (blank screen), controlled by
  `loading`.
- `ProtectRoute.jsx` and `Can.jsx` reference `can(perm)` from the auth context, but
  `AuthContext` currently only exposes `{ user, login, logout }` — `can` is missing, so any
  usage of `<Can>` or `ProtectedRoute perm=...` would crash until it is added.

---

### 3.3 POST `/auth/v1/create-register-request` — resident access request

- **File:** `src/pages/auth/Register.jsx:29` (`submit` handler).
- **Auth:** none.
- **Purpose:** submit a registration request; an admin later approves or rejects it and a user
  account is created.

**Request body**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `name` | string | yes | Full name. |
| `email` | string | yes | Email, HTML `type="email"` validated. |
| `property` | string | yes | Select: `Apex Towers`, `Parkside Residences`, `The Grove`, `Harbor House`. |
| `unit` | string | yes | e.g. `4B`. |
| `password` | string | yes | HTML `minLength={8}`. |

```json
{
  "name": "Morgan Lee",
  "email": "morgan.l@example.com",
  "property": "Apex Towers",
  "unit": "4B",
  "password": "atleast8chars"
}
```

**Expected response** (200) — the code does not read any field from it; any 2xx is treated
as success and switches to the "Request sent." screen.

Actual backend shape for reference:

```json
{ "data": { "request_id": "...", "name": "...", "email": "...", "property": "...", "unit": "...", "status": "pending" } }
```

**Errors**

| Status | When | Message |
| --- | --- | --- |
| 400 | Duplicate email/constraint (backend raises `ValueError`) | `detail` string |
| 500 | Database error | backend detail string |

---

### 3.4 GET `/admin/v1/overview/stats` — dashboard stat cards

- **File:** `src/pages/admin/Overview.jsx:16` via `useApi('/admin/v1/overview/stats')`.
- **Auth:** Bearer token.
- **Purpose:** populate the four stat cards (Pending approvals, Active dispatches, Avg
  resolution time, SLA breaches).

**Request data:** none.

**Expected response** (200)

```json
{
  "data": {
    "pending_approvals": 8,
    "active_dispatches": 24,
    "avg_resolution_hours": null,
    "sla_breaches": null
  }
}
```

**How fields are displayed**

| Field | Type | Display |
| --- | --- | --- |
| `data.pending_approvals` | number | null | zero-padded 2 digits, `—` when null |
| `data.active_dispatches` | number | null | shown as-is, `—` when null |
| `data.avg_resolution_hours` | number | null | `<n>h`, `—` when null |
| `data.sla_breaches` | number | null | zero-padded 2 digits, `—` when null |

**Notes**

- Backend currently returns hard-coded stub values from
  `server/src/server/app/routes/admin_route.py` (`/overview/stats`).
- If the request fails, the page shows "Couldn't load stats: <error>".
- `stats.reload()` is called after approving a work order.

---

### 3.5 GET `/admin/v1/work-orders?approval_status=pending_approval` — approval queue

- **File:** `src/pages/admin/Overview.jsx:18` via `useApi`.
- **Auth:** Bearer token.
- **Purpose:** load the work orders that are waiting for admin approval and show them as cards.

**Query parameters**

| Name | Value | Notes |
| --- | --- | --- |
| `approval_status` | `pending_approval` | Sent by the frontend; **backend currently ignores it** and returns all work orders. |

**Expected response** (200)

```json
{
  "data": [
    {
      "order_id": "WO-1042",
      "created_by": "ai",
      "category": "plumbing",
      "estimated_cost": 680,
      "issue_description": "Kitchen sink leak worsening",
      "unit_number": "4B",
      "ai_rationale": "Pipe repair + pressure test · 96% temp match",
      "contractor_id": "CON-004",
      "contractor_name": "FlowFix Plumbing",
      "contractor_rating": 4.9
    }
  ]
}
```

**Fields actually used by the card**

| Field | Used for |
| --- | --- |
| `order_id` | card key, label, link to `/admin/work-orders/:id`, approve URL |
| `created_by` | shows the "AI draft" badge when it equals `'ai'` |
| `category` | shown after `order_id` |
| `estimated_cost` | formatted as currency |
| `issue_description` | card title |
| `unit_number` | "Unit ..." line |
| `ai_rationale` | AI rationale box (only if present) |
| `contractor_name` / `contractor_rating` | contractor line |
| `contractor_id` | "Approve dispatch" is disabled when it is missing |

**Notes / mismatch**

- The backend's `GET /admin/v1/work-orders` currently returns raw `WorkOrders` rows:
  `order_id, ticket_id, unit_number, contractor_id, issue_description, estimated_cost,
  approval_status, created_at` — it does **not** join contractor and does **not** include
  `category`, `created_by`, `ai_rationale`, `contractor_name`, `contractor_rating`, and it
  ignores the query filter. Until the backend adds these, the queue will show all orders and
  the Approve button will be disabled (no `contractor_id` on rows lacking one,
  and no contractor name/rating).

---

### 3.6 POST `/admin/v1/work-orders/{order_id}/approve` — approve a draft dispatch

- **File:** `src/pages/admin/Overview.jsx:34` (`approve` handler, inside the confirmation
  modal's "Confirm dispatch" button).
- **Auth:** Bearer token.
- **Purpose:** approve the AI-created work order so the contractor and tenant can be notified.

**Path parameter**

| Name | Value | Notes |
| --- | --- | --- |
| `order_id` | e.g. `WO-1042` | Taken from the selected queue item (`confirm.order_id`). |

**Request body:** none sent by the frontend (`api(path, { method: 'POST' })` → no `body`).

**Expected response** (200) — body is ignored; the page then closes the modal and calls
`queue.reload()` and `stats.reload()`.

Actual backend returns:

```json
{ "data": [] }
```

**Errors**

| Status | When | Frontend shows |
| --- | --- | --- |
| 401 | Caller not authenticated | `detail` |
| 409 | Work order is not awaiting approval | `detail` (e.g. "Work order is not awaiting approval") |
| 422 | See caveat below | validation error message |

**Caveat (important)**

The backend `approve` route declares `payload: TicketUpdate` (required fields
`ticket_id` and `status`), but the frontend sends **no body**. FastAPI will reject the call
with **422 Unprocessable Entity** until either the frontend sends
`{ status: "Dispatched" }` (the backend overwrites `ticket_id` with `order_id`) or the backend
makes the payload optional. Also note the route expects `status` to be one of
`"Triage" | "Awaiting approval" | "Dispatched" | "Completed"`.

---

### 3.7 POST `/tenant/v1/report-issue` — submit a maintenance request

- **File:** `src/pages/user/ReportIssue.jsx:26` (`submit` handler).
- **Auth:** Bearer token (tenant).
- **Purpose:** create a ticket for the signed-in resident's unit.

**Request body**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `category` | string | yes | Sent lowercased: `plumbing`, `hvac`, or `electrical` (UI buttons: Plumbing / HVAC / Electrical). Must match the backend `Literal`. |
| `urgency` | string | yes | Sent lowercased: `standard` or `urgent`. |
| `issue_description` | string | yes | Trimmed. Frontend blocks empty; backend requires 5–2000 chars. |

```json
{
  "category": "plumbing",
  "urgency": "standard",
  "issue_description": "Water collects around the sink when I turn it on."
}
```

**Expected response** (200)

The frontend reads `res?.data ?? res` into `created` and uses **`created?.order_id`** in the
success card (so it can show the ticket reference).

Actual backend returns:

```json
{ "data": "b1f2c3d4-...-uuid" }
```

**Mismatch**

The backend returns the ticket UUID as a bare string under `data` (no `order_id` key), so
`created.order_id` is `undefined` and the success card shows no reference number. Either the
backend should return `{ "data": { "order_id": ticket_id } }` or the page should display
`created` directly.

**Errors**

| Status | When | Message |
| --- | --- | --- |
| 401 | Missing/expired token | redirects to login + throws |
| 422 | Invalid category/urgency or description too short/long | formatted Pydantic errors |

**Success behaviour:** sets `done = true` and shows the "Request received." card with a
"Track this request" button linking to `/app/tickets`.

---

### 3.8 GET `/tenant/v1/my-tickets` — resident's active tickets

- **File:** `src/pages/user/MyTickets.jsx:12` via `useApi('/tenant/v1/my-tickets')`.
- **Auth:** Bearer token (tenant).
- **Purpose:** list the resident's tickets with a 4-step status tracker
  (Submitted → Triage → Dispatched → Completed).

**Request data:** none — backend filters by the authenticated user's `user_id`.

**Expected response** (200)

```json
{
  "data": [
    {
      "order_id": "WO-1042",
      "status": "pending_approval",
      "category": "Plumbing",
      "issue_description": "Kitchen sink leak worsening",
      "created_at": "2026-12-26T09:42:00Z",
      "visit_window": "Today, 2:00–4:00 PM",
      "contractor_name": "FlowFix Plumbing"
    }
  ]
}
```

**Fields used**

| Field | Used for |
| --- | --- |
| `order_id` | card key and label |
| `status` | mapped to a step index and a badge label |
| `category` | shown next to the id |
| `issue_description` | card title |
| `created_at` | "Submitted <local date>" — must be parseable by `new Date()` |
| `visit_window` | scheduled-visit banner (if present); otherwise "Your property manager is reviewing the repair." |
| `contractor_name` | shown with the visit window |

**Status mapping in the page**

| Backend status | Step index | Badge label |
| --- | --- | --- |
| `pending_approval` | 1 | Awaiting approval |
| `rejected` | 1 | Under review |
| `approved` | 2 | Scheduled |
| `dispatched` | 2 | Dispatched |
| `completed` | 3 | Completed |
| anything else | 1 (default) | raw status string |

**Notes / mismatch**

- Backend `GET /tenant/v1/my-tickets` currently returns raw `TicketsLogs` rows, whose
  key is **`ticket_id`** (not `order_id`) and whose default status is `"Triage"` (not in the
  frontend mapping, so it falls back to step 1 and shows the raw label "Triage"). Fields
  `visit_window` and `contractor_name` exist on the ticket model but are not populated
  until dispatch. Update one side so the keys/status values line up.
- Loading / error / empty states are handled in the page.

---

### 3.9 GET `/admin/v1/register-requests` — access-request list

- **File:** `src/pages/admin/AccessRequests.jsx:16` via `useApi` (admin page "Access requests",
  route `/admin/access-requests`).
- **Auth:** Bearer token with an admin-role user (non-admin → 403, no/invalid token → 401).
- **Backend:** `GET /admin/v1/register-requests` in `server/src/server/routers/admin.py`, backed by
  `RegisterRequestRepository.get_all()`.
- **Purpose:** list resident registration requests so an admin can approve or reject pending ones.

**Request data:** none. Filtering by status (Pending / Approved / Rejected / All) and sorting
newest-first is done client-side from the returned array.

**Expected response** (200)

```json
{
  "data": [
    {
      "request_id": "req-uuid",
      "name": "Morgan Lee",
      "email": "morgan.l@example.com",
      "property": "Apex Towers",
      "unit": "4B",
      "status": "pending",
      "requested_at": "2026-12-26T09:42:00Z"
    }
  ]
}
```

| Field | Used for |
| --- | --- |
| `request_id` | React key, approve/reject payload |
| `name` | card title |
| `email` | contact line |
| `property` / `unit` | unit line |
| `status` | badge (`pending` amber, `approved` emerald, `rejected` rose) and tab filter |
| `requested_at` | "Requested <local date>" and sort order |

`hashed_password` is returned by the backend but never rendered.

---

### 3.10 PATCH `/admin/v1/register-request/disposition` — approve or reject a request

- **File:** `src/pages/admin/AccessRequests.jsx:51` (`confirm` handler, from the Approve/Reject
  confirmation modal).
- **Auth:** Bearer token (admin).
- **Purpose:** set the request status; on `approved` the backend also creates a user account
  from the request.

**Request body** (`RegisterRequestDisposition`)

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `request_id` | string | yes | From the selected request. |
| `status` | `"approved" \| "rejected"` | yes | Chosen by which button opened the modal. |
| `role` | `"tenant" \| "admin"` | yes | Backend requires it even for rejections; modal lets the admin pick for approvals (default `tenant`). |
| `permission` | `"tenant" \| "admin"` | yes | Sent equal to `role`. |

```json
{ "request_id": "req-uuid", "status": "approved", "role": "tenant", "permission": "tenant" }
```

**Expected response**

- On approve: `{ "data": <created user> }`; frontend ignores the body and reloads the list.
- On reject: backend returns no body (200); frontend treats any 2xx as success and reloads.

**Errors**

| Status | When | Frontend shows |
| --- | --- | --- |
| 400 | Invalid value / constraint violation | `detail` inside the modal |
| 404 | Request id not found | `detail` inside the modal |
| 500 | Database error | `detail` inside the modal |

**Notes**

- Pending rows show Approve and Reject buttons; already-processed rows show no actions.
- After success, `reload()` re-fetches the full list so badges and tabs reflect the new status.

---

### 3.11 GET `/admin/v1/contractors` — contractor directory

- **File:** `src/pages/admin/Contractors.jsx:8` via `useApi` (admin page "Contractors", route
  `/admin/contractors`).
- **Auth:** Bearer token.
- **Backend:** `GET /admin/v1/contractors` in `server/src/server/routers/admin.py`, backed by
  `ContractorRepository.get_all()` (sorted by `vendor_name`).

**Request data:** none.

**Expected response** (200)

```json
{
  "data": [
    {
      "contractor_id": "c0a8012e-...",
      "vendor_name": "FlowFix Plumbing",
      "trade": "plumbing",
      "rating": 4.9,
      "contact_email": "ops@flowfix.example",
      "is_active": true
    }
  ]
}
```

| Field | Used for |
| --- | --- |
| `contractor_id` | React key |
| `vendor_name` | card title |
| `trade` | trade line (capitalized via CSS) |
| `rating` | "★ 4.9" (one decimal) |
| `contact_email` | contact line |
| `is_active` | Active (emerald) / Inactive (zinc) badge |

Loading, error, and empty states are handled in the page.

---

## 4. Pages that do NOT call the API (mock data)

These pages render from `src/data/mock.js` and make no network requests. If you are wiring up
new endpoints, these are the candidates:

| Page | File | Data source |
| --- | --- | --- |
| Admin → Work orders list | `src/pages/admin/WorkOrders.jsx` | `workOrders` mock |
| Admin → Work order detail + approve/override/chat | `src/pages/admin/WorkOrderDetail.jsx` | `workOrders`, `contractors` mock; local state only |
| Admin → Properties | `src/pages/admin/Properties.jsx` | `properties` mock |
| Admin → Reports | `src/pages/admin/Reports.jsx` | `weekly`, `spend` mock |
| Tenant → Account | `src/pages/user/Account.jsx` | local state only (Save does nothing persistent) |

All admin "Export / Add / Invite" buttons are non-functional placeholders.

---

## 5. Backend endpoints that exist but are not called by the frontend yet

Useful when extending the app (all in `server/src/server/app/routes/`):

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/admin/v1/register-request/{request_id}` | one registration request (not used; the page only lists all) |
| GET | `/auth/v1/admin/dashboard` | admin-only permission check |
| POST | `/agent/v1/chat` | **AI agent chat.** Body: `{ thread_id, query }`. Returns `{ status: "paused", thread_id, proposal, errors }` when a work-order draft awaits approval, or `{ status: "completed", reply }` |
| POST | `/agent/v1/resume` | **approve/reject an AI proposal.** Body: `{ thread_id, decision: "approve"|"reject" }`. On approve, writes the `WorkOrders` row and returns `{ status, decision, order_id, reply }` (or `paused` with a new proposal) |
| GET | `/health`, `/human_in_loop` | health stubs |

The `/agent/v1/*` endpoints require the caller to hold `WORKORDER_MANAGE` (chat) /
`DISPATCH_APPROVE` (resume) permissions and use a JWT; the frontend does not have any UI for
them yet (the "agent" folder this README lives in is a natural place to document/build that).

---

## 6. Quick checklist of known mismatches

| Endpoint | Issue |
| --- | --- |
| `POST /admin/v1/work-orders/{id}/approve` | Frontend sends no body, backend requires `TicketUpdate` (`status` required) → 422. |
| `GET /admin/v1/overview/stats` | Backend returns hard-coded stub numbers. |
| `GET /admin/v1/work-orders` | Frontend ignores filter; backend ignores `approval_status`, returns raw rows without contractor/category/AI fields. |
| `POST /tenant/v1/report-issue` | Frontend reads `created.order_id`; backend returns bare ticket id string under `data`. |
| `GET /tenant/v1/my-tickets` | Frontend expects `order_id` + lower-case statuses; backend returns `ticket_id` + "Triage" etc. |
| Auth context | `can()` referenced by `Can.jsx` / `ProtectedRoute.jsx` but not provided by `AuthContext`. |
