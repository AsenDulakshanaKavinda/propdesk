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
| 4 | GET | `/admin/v1/overview/stats` | `src/pages/admin/Overview.jsx:16` | No (backend has no guard) |
| 5 | GET | `/admin/v1/work-orders` | `src/pages/admin/Overview.jsx:18` | No (backend has no guard) |
| 6 | POST | `/admin/v1/work-orders/{order_id}/decision` | `src/pages/admin/Overview.jsx:34` | Yes (admin/manager) |
| 7 | POST | `/user/v1/tickets` | `src/pages/user/ReportIssue.jsx:26` | Yes (resident) |
| 8 | GET | `/user/v1/tickets` | `src/pages/user/MyTickets.jsx:14` | Yes (resident) |
| 9 | GET | `/admin/v1/register-requests` | `src/pages/admin/AccessRequests.jsx:16` | Yes (admin) |
| 10 | PATCH | `/admin/v1/register-request/disposition` | `src/pages/admin/AccessRequests.jsx:51` | Yes (admin) |
| 11 | GET | `/admin/v1/contractors` | `src/pages/admin/Contractors.jsx:8` | Yes (admin) |
| 12 | GET | `/admin/v1/work-orders` | `src/pages/admin/WorkOrders.jsx:34` | Yes (admin) |
| 13 | POST | `/admin/v1/work-orders/{order_id}/decision` | `src/pages/admin/WorkOrders.jsx:51` | Yes (admin/manager) |
| 14 | GET | `/admin/v1/work-orders/{order_id}` | `src/pages/admin/WorkOrderDetail.jsx:35` | No (backend has no guard) |
| 15 | GET | `/admin/v1/contractors` | `src/pages/admin/WorkOrderDetail.jsx:37` | Yes (admin) |
| 16 | POST | `/admin/v1/work-orders/{order_id}/decision` | `src/pages/admin/WorkOrderDetail.jsx:52` | Yes (admin/manager) |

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

- Backend computes these from the database in `GET /admin/v1/overview/stats`
  (`server/src/server/routers/admin.py`): pending approvals = work orders in
  `pending_approval`, active dispatches = work orders in `dispatched`,
  avg resolution hours = mean of ticket `created_at` → `repair_date` (null when none),
  sla breaches = 0 (no SLA tracking yet).
- If the request fails, the page shows "Couldn't load stats: <error>".
- `stats.reload()` is called after approving a work order.

---

### 3.5 GET `/admin/v1/work-orders` — pending approval queue

- **File:** `src/pages/admin/Overview.jsx:18` via `useApi('/admin/v1/work-orders')`.
- **Auth:** Bearer token (backend list endpoint has no role guard).
- **Purpose:** load work orders and show the ones with `approval_status = "pending_approval"`
  as cards. The filter is applied client-side because the backend returns all work orders.

**Response** (200) is the standard work order list (`{ data: [WorkOrderResponse] }`).

**Fields used by the card**

| Field | Used for |
| --- | --- |
| `order_id` | card key, short 8-char label, decision URL, link to `/admin/work-orders/:id` |
| `estimated_cost` | formatted as currency |
| `issue_description` | card title (links to `/admin/work-orders`) |
| `ticket_id` | short 8-char "Ticket …" line |
| `contractor_id` | short 8-char contractor label; "Approve dispatch" is disabled when missing |

---

### 3.6 POST `/admin/v1/work-orders/{order_id}/decision` — approve from the dashboard

- **File:** `src/pages/admin/Overview.jsx:35` (`approve` handler, inside the confirmation
  modal's "Confirm dispatch" button).
- **Auth:** Bearer token, role `admin` or `manager` (same endpoint as section 3.13).
- **Purpose:** approve the pending work order so the linked ticket moves to `in_progress` and
  the paused agent thread resumes.

**Path parameter:** `order_id` = selected queue item's `order_id`.

**Request body**

```json
{ "decision": "approved" }
```

**Success behaviour:** closes the modal, then calls `queue.reload()` and `stats.reload()`.

**Errors**

| Status | When | Frontend shows |
| --- | --- | --- |
| 401 | Caller not authenticated | `detail` |
| 403 | Caller is not admin/manager | `detail` |
| 404 | Unknown `order_id` | `detail` |
| 409 | Work order is not awaiting approval | `detail` |
| 422 | Invalid body | validation error message |

---

### 3.7 POST `/user/v1/tickets` — submit a maintenance request

- **File:** `src/pages/user/ReportIssue.jsx:26` (`submit` handler).
- **Auth:** Bearer token (resident account).
- **Backend:** `POST /user/v1/tickets` in `server/src/server/routers/user.py`, backed by
  `TicketRepository.create`. The signed-in user is resolved through `get_current_user` (which
  uses `UserRepository`), and the user's tenant record is looked up with
  `TenantRepository.get_by_user_id`.
- **Purpose:** create a ticket for the signed-in resident.

**Request body**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `category` | string | yes | Sent lowercased: `plumbing`, `hvac`, or `electrical` (UI buttons: Plumbing / HVAC / Electrical). |
| `urgency` | string | no | Sent lowercased: `low`, `medium`, `high`, or `emergency` (UI buttons: Low / Medium / High / Emergency; defaults to `medium`). |
| `issue_description` | string | yes | Trimmed. Frontend blocks empty; backend requires 5–2000 chars. |

```json
{
  "category": "plumbing",
  "urgency": "medium",
  "issue_description": "Water collects around the sink when I turn it on."
}
```

**Expected response** (201)

```json
{
  "data": {
    "ticket_id": "b1f2c3d4-...",
    "user_id": "1a2b3c4d-...",
    "tenant_id": "9e8f7a6b-...",
    "category": "plumbing",
    "urgency": "medium",
    "issue_description": "Water collects around the sink when I turn it on.",
    "status": "open",
    "repair_date": null,
    "created_at": "2026-12-27T10:15:00Z",
    "updated_at": "2026-12-27T10:15:00Z"
  }
}
```

The success card shows the first 8 characters of `data.ticket_id` (uppercased) as the
reference, then links to `/app/tickets`.

**Errors**

| Status | When | Message |
| --- | --- | --- |
| 400 | The account has no linked tenant record | "No tenant record is linked to your account" |
| 401 | Missing/expired token | redirects to login + throws |
| 422 | Invalid category/urgency or description too short/long | formatted Pydantic errors |

**Success behaviour:** sets `done = true` and shows the "Request received." card with a
"Track this request" button linking to `/app/tickets`.

**Background triage:** after the response is sent, the backend runs the triage agent for the
new ticket. If the agent proposes a work order (and the contractor and cost pass validation),
a `WorkOrders` row is saved with `approval_status = "pending_approval"` and appears in the
admin Work orders page for a human decision. A ticket that already has an active work order is
not processed again. Failures are logged only and never fail the ticket request. The agent
model is configured by `AGENT_MODEL` in `server/.env` (default `groq:openai/gpt-oss-20b`
with `GROQ_API_KEY`). A ticket whose triage failed can be re-run by an admin/manager with
`POST /admin/v1/tickets/{ticket_id}/triage`.

---

### 3.8 GET `/user/v1/tickets` — resident's tickets

- **File:** `src/pages/user/MyTickets.jsx:14` via `useApi('/user/v1/tickets')`.
- **Auth:** Bearer token (resident account).
- **Backend:** `GET /user/v1/tickets` in `server/src/server/routers/user.py`, backed by
  `TicketRepository.get_by_user_id` (newest first).
- **Purpose:** list the signed-in resident's tickets with a 4-step status tracker
  (Submitted → In progress → Resolved → Closed).

**Request data:** none — the backend filters by the authenticated user's `user_id`.

**Expected response** (200)

```json
{
  "data": [
    {
      "ticket_id": "b1f2c3d4-...",
      "user_id": "1a2b3c4d-...",
      "tenant_id": "9e8f7a6b-...",
      "category": "Plumbing",
      "urgency": "low",
      "issue_description": "Kitchen sink leak worsening",
      "status": "open",
      "repair_date": null,
      "created_at": "2026-12-26T09:42:00Z",
      "updated_at": "2026-12-26T09:42:00Z"
    }
  ]
}
```

**Fields used**

| Field | Used for |
| --- | --- |
| `ticket_id` | card key and 8-char reference label |
| `status` | step index + badge label/tone (see table below) |
| `category` | shown next to the reference (capitalized via CSS) |
| `urgency` | shown next to category (capitalized via CSS) |
| `issue_description` | card title |
| `created_at` | "Submitted <local date>" — must be parseable by `new Date()` |
| `repair_date` | "Repair scheduled: <local date>" banner when present; otherwise "Your property manager is reviewing the repair." |

**Status mapping in the page**

| Backend status | Step index | Badge label | Badge tone |
| --- | --- | --- | --- |
| `open` | 0 | Open | amber |
| `in_progress` | 1 | In progress | indigo |
| `resolved` | 2 | Resolved | emerald |
| `closed` | 3 | Closed | zinc |
| `cancelled` | tracker hidden | Cancelled | rose |

**Notes**

- Cancelled tickets hide the step tracker and show a cancellation notice instead.
- Loading / error / empty states are handled in the page.

---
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

### 3.12 GET `/admin/v1/work-orders` — work orders list

- **File:** `src/pages/admin/WorkOrders.jsx:33` via `useApi` (admin page "Work orders",
  route `/admin/work-orders`).
- **Auth:** Bearer token.
- **Backend:** `GET /admin/v1/work-orders` in `server/src/server/routers/admin.py`, backed by
  `WorkOrderRepository.get_all()` (newest first).

**Request data:** none. Status tabs and the search box filter client-side.

**Expected response** (200)

```json
{
  "data": [
    {
      "order_id": "0f7c2e1a-...",
      "ticket_id": "9b4d...",
      "tenant_id": "1a2b...",
      "contractor_id": "c0a8..." ,
      "issue_description": "Kitchen sink leak worsening",
      "estimated_cost": 680.0,
      "approval_status": "pending_approval",
      "approval_note": null,
      "created_at": "2026-12-27T10:15:00Z",
      "updated_at": "2026-12-27T10:15:00Z"
    }
  ]
}
```

| Field | Used for |
| --- | --- |
| `order_id` | React key, short 8-char reference, search |
| `issue_description` | row title, search |
| `estimated_cost` | Estimate column (2-decimal currency) |
| `approval_status` | Status badge, tab filter, and whether Approve/Reject buttons show |
| `approval_note` | Decision note under the status badge (when present) |
| `contractor_id` | Contractor column (short id, or "Unassigned" when null) |
| `created_at` | Created column (local date/time) |
| `ticket_id`, `tenant_id`, `updated_at` | returned but not displayed yet |

**Status values and labels**

| `approval_status` | Badge label | Tone |
| --- | --- | --- |
| `pending_approval` | Pending approval | amber |
| `approved` | Approved | indigo |
| `dispatched` | Dispatched | indigo |
| `rejected` | Rejected | rose |
| `completed` | Completed | emerald |
| `cancelled` | Cancelled | zinc |

**Notes**

- Rows with `approval_status = "pending_approval"` show **Approve** and **Reject** buttons in
  the Actions column. Approve sends the decision immediately; Reject opens a modal for an
  optional note. Both call the decision endpoint (section 3.13) and reload the list.
- Clicking an issue/order opens that work order's detail page (`/admin/work-orders/:id`,
  section 3.14). The Overview approval queue card title and **Review** button link there too.
- Loading, error, and empty ("No matching work orders…") states are handled.

---

### 3.13 POST `/admin/v1/work-orders/{order_id}/decision` — approve or reject a work order

- **File:** `src/pages/admin/WorkOrders.jsx:50` (`decide` handler).
- **Auth:** Bearer token, role `admin` or `manager`.
- **Backend:** `POST /admin/v1/work-orders/{order_id}/decision` in
  `server/src/server/routers/admin.py`, backed by `WorkOrderRepository.get_by_order_id` and
  `WorkOrderRepository.set_approval_status`.

**Request body**

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `decision` | string | yes | `approved` or `rejected` |
| `note` | string | no | Optional reason, max 1000 chars; shown under the status badge |

```json
{ "decision": "rejected", "note": "Use in-house crew" }
```

**Expected response** (200)

```json
{
  "data": {
    "order_id": "0f7c2e1a-...",
    "ticket_id": "9b4d...",
    "tenant_id": "1a2b...",
    "contractor_id": "c0a8...",
    "issue_description": "Kitchen sink leak worsening",
    "estimated_cost": 680.0,
    "approval_status": "approved",
    "approval_note": "go ahead",
    "created_at": "2026-12-27T10:15:00Z",
    "updated_at": "2026-12-27T12:00:00Z"
  }
}
```

**Errors**

| Status | When | Detail |
| --- | --- | --- |
| 401 | Missing/expired token | authentication error |
| 403 | Caller is not admin/manager | permission error |
| 404 | Unknown `order_id` | "Work order not found" |
| 409 | Work order is not `pending_approval` | "Work order has already been decided" |
| 422 | Invalid decision value or note too long | validation errors |

**Behaviour**

- Approving sets `approval_status = "approved"` and moves the linked ticket from `open` to
  `in_progress`. Rejecting sets `approval_status = "rejected"` and leaves the ticket open.
- If the order was created by the triage agent, the paused agent thread is resumed in the
  background with the approve/reject decision so the draft tool runs only after approval.
- The resident sees the result in `MyTickets` (status badge / tracker).

---

### 3.14 GET `/admin/v1/work-orders/{order_id}` — work order detail

- **File:** `src/pages/admin/WorkOrderDetail.jsx:35` via `useApi` (route
  `/admin/work-orders/:id`, reached from Overview queue cards and the Work orders table).
- **Auth:** Bearer token (backend read endpoint has no role guard). The page also calls
  `GET /admin/v1/contractors` (`WorkOrderDetail.jsx:37`) to resolve the contractor's name,
  trade, rating and email.
- **Backend:** `GET /admin/v1/work-orders/{order_id}` in
  `server/src/server/routers/admin.py`.

**Expected response** (200)

```json
{ "data": { "order_id": "...", "ticket_id": "...", "tenant_id": "...", "contractor_id": "...", "issue_description": "...", "estimated_cost": 680.0, "approval_status": "pending_approval", "approval_note": null, "created_at": "...", "updated_at": "..." } }
```

**Errors:** 404 when `order_id` is unknown ("Work order not found"); 422 for a non-UUID id.

**Page behaviour**

- Shows the issue description, decision note (when present), status badge, estimated cost,
  contractor (vendor name/trade/rating/email when found), order/ticket/tenant ids, and
  created/updated timestamps.
- For `pending_approval` orders it shows **Approve dispatch** and **Reject** buttons. Approve
  posts the decision immediately; Reject opens a modal for an optional reason. Both call
  `POST /admin/v1/work-orders/{order_id}/decision` (section 3.13) and reload the detail.
- Loading, error ("Couldn't load work order: …"), and not-found states are handled.

---

## 4. Pages that do NOT call the API (mock data)

These pages render from `src/data/mock.js` and make no network requests. If you are wiring up
new endpoints, these are the candidates:

| Page | File | Data source |
| --- | --- | --- |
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
| GET | `/health`, `/human_in_loop` | health stubs |
| POST | `/admin/v1/tickets/{ticket_id}/triage` | re-run background triage for a ticket (admin/manager); returns 202 with `{ data: { ticket_id, status: "scheduled" } }` |

**AI triage workflow:** there is no separate agent endpoint. `POST /user/v1/tickets` triggers
the triage agent in the background (`server/src/server/automation/service.py`), which uses the
MCP tools in `server/src/server/automation/mcp_server/` and pauses for human approval. The
draft becomes a `pending_approval` work order, decided via the admin decision endpoint
(section 3.13).

---

## 6. Quick checklist of known mismatches

| Endpoint | Issue |
| --- | --- |
| `PATCH /admin/v1/register-request/disposition` | Called by `AccessRequests.jsx`; endpoint does not exist in the backend (404). |
| Auth context | `can()` referenced by `Can.jsx` / `ProtectedRoute.jsx` but not provided by `AuthContext`. |
