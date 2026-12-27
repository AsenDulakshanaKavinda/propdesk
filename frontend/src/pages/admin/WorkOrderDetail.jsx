import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ChevronLeft } from 'lucide-react'
import { Card, PageHeader } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import Modal from '../../components/ui/Modal.jsx'
import { useApi } from '../../lib/useApi.js'
import { api } from '../../lib/api.js'

const STATUS_LABEL = {
  pending_approval: 'Pending approval',
  approved: 'Approved',
  dispatched: 'Dispatched',
  rejected: 'Rejected',
  completed: 'Completed',
  cancelled: 'Cancelled',
}
const STATUS_TONE = {
  pending_approval: 'amber',
  approved: 'indigo',
  dispatched: 'indigo',
  rejected: 'rose',
  completed: 'emerald',
  cancelled: 'zinc',
}

const money = (n) => `$${Number(n ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const shortId = (id) => String(id ?? '').slice(0, 8).toUpperCase()
const fmtDateTime = (v) => (v ? new Date(v).toLocaleString() : '—')

export default function WorkOrderDetail() {
  const { id } = useParams()
  // GET /admin/v1/work-orders/{order_id}
  const { data: res, loading, error, reload } = useApi(`/admin/v1/work-orders/${id}`)
  // GET /admin/v1/contractors (used to show the contractor's name and trade)
  const { data: contractorsRes } = useApi('/admin/v1/contractors')

  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')
  const [rejectOpen, setRejectOpen] = useState(false)
  const [rejectNote, setRejectNote] = useState('')

  const wo = res?.data
  const contractor = (contractorsRes?.data ?? []).find((c) => c.contractor_id === wo?.contractor_id)

  async function decide(decision, note) {
    setBusy(true)
    setActionError('')
    try {
      // POST /admin/v1/work-orders/{order_id}/decision
      await api(`/admin/v1/work-orders/${id}/decision`, {
        method: 'POST',
        body: { decision, ...(note?.trim() ? { note: note.trim() } : {}) },
      })
      setRejectOpen(false)
      setRejectNote('')
      reload()
    } catch (e) {
      setActionError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (loading && !wo) {
    return (
      <>
        <Link to="/admin/work-orders" className="mb-3 inline-flex items-center gap-1 text-sm text-zinc-500 hover:text-zinc-900"><ChevronLeft size={16} /> Work orders</Link>
        <p className="text-sm text-zinc-500">Loading work order…</p>
      </>
    )
  }

  if (error && !wo) {
    return (
      <>
        <Link to="/admin/work-orders" className="mb-3 inline-flex items-center gap-1 text-sm text-zinc-500 hover:text-zinc-900"><ChevronLeft size={16} /> Work orders</Link>
        <p className="text-sm text-rose-600" role="alert">Couldn’t load work order: {error}</p>
      </>
    )
  }

  if (!wo) {
    return (
      <p className="text-sm text-zinc-500">
        Work order not found. <Link to="/admin/work-orders" className="text-indigo-600">Back to work orders</Link>
      </p>
    )
  }

  const isPending = wo.approval_status === 'pending_approval'

  return (
    <>
      <Link to="/admin/work-orders" className="mb-3 inline-flex items-center gap-1 text-sm text-zinc-500 hover:text-zinc-900"><ChevronLeft size={16} /> Work orders</Link>
      <PageHeader
        title={wo.issue_description}
        subtitle={`Order ${shortId(wo.order_id)} · Ticket ${wo.ticket_id ? shortId(wo.ticket_id) : '—'}`}
      >
        <Badge tone={STATUS_TONE[wo.approval_status]}>
          {STATUS_LABEL[wo.approval_status] ?? wo.approval_status}
        </Badge>
      </PageHeader>

      {isPending && (
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-amber-50 p-4 text-sm text-amber-800">
          <span>This work order is waiting for approval. Approving moves the ticket to in progress and notifies the contractor.</span>
          <div className="flex gap-2">
            <Button variant="danger" onClick={() => { setRejectOpen(true); setRejectNote(''); setActionError('') }} disabled={busy}>
              Reject
            </Button>
            <Button onClick={() => decide('approved')} disabled={busy}>
              {busy ? 'Saving…' : 'Approve dispatch'}
            </Button>
          </div>
        </div>
      )}

      {wo.approval_status === 'approved' && (
        <div className="mb-6 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-700">
          This work order has been approved.
        </div>
      )}
      {wo.approval_status === 'rejected' && (
        <div className="mb-6 rounded-xl bg-rose-50 p-4 text-sm text-rose-700">
          This work order was rejected.
        </div>
      )}

      {actionError && !rejectOpen && (
        <p className="mb-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700" role="alert">
          {actionError}
        </p>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Card>
            <h2 className="mb-2 font-semibold">Issue description</h2>
            <p className="whitespace-pre-wrap text-sm text-zinc-600">{wo.issue_description}</p>
          </Card>
          {wo.approval_note && (
            <Card>
              <h2 className="mb-2 font-semibold">Decision note</h2>
              <p className="whitespace-pre-wrap text-sm text-zinc-600">{wo.approval_note}</p>
            </Card>
          )}
        </div>

        <Card className="h-fit">
          <h2 className="mb-3 font-semibold">Work order details</h2>
          <dl className="space-y-3 text-sm">
            <div>
              <dt className="text-xs text-zinc-500">Status</dt>
              <dd className="mt-0.5">
                <Badge tone={STATUS_TONE[wo.approval_status]}>
                  {STATUS_LABEL[wo.approval_status] ?? wo.approval_status}
                </Badge>
              </dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Estimated cost</dt>
              <dd className="mt-0.5 text-lg font-semibold">{money(wo.estimated_cost)}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Contractor</dt>
              <dd className="mt-0.5">
                {contractor ? (
                  <>
                    <p className="font-medium">{contractor.vendor_name}</p>
                    <p className="text-xs text-zinc-500">{contractor.trade} · ★ {contractor.rating}</p>
                    {contractor.contact_email && <p className="text-xs text-zinc-500">{contractor.contact_email}</p>}
                  </>
                ) : wo.contractor_id ? (
                  <span className="font-mono text-xs" title={wo.contractor_id}>{shortId(wo.contractor_id)}</span>
                ) : (
                  <span className="text-zinc-400">Unassigned</span>
                )}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Order ID</dt>
              <dd className="font-mono text-xs" title={wo.order_id}>{wo.order_id}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Ticket</dt>
              <dd className="font-mono text-xs" title={wo.ticket_id ?? ''}>{wo.ticket_id ? shortId(wo.ticket_id) : '—'}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Tenant</dt>
              <dd className="font-mono text-xs" title={wo.tenant_id}>{shortId(wo.tenant_id)}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Created</dt>
              <dd>{fmtDateTime(wo.created_at)}</dd>
            </div>
            <div>
              <dt className="text-xs text-zinc-500">Updated</dt>
              <dd>{fmtDateTime(wo.updated_at)}</dd>
            </div>
          </dl>
        </Card>
      </div>

      <Modal open={rejectOpen} title="Reject work order?" onClose={() => { if (!busy) { setRejectOpen(false); setRejectNote(''); setActionError('') } }}>
        <p className="text-sm text-zinc-500">{shortId(wo.order_id)} · {wo.issue_description}</p>
        <label className="mt-4 block text-sm font-medium" htmlFor="reject-note">Reason (optional)</label>
        <textarea
          id="reject-note"
          value={rejectNote}
          onChange={(e) => setRejectNote(e.target.value)}
          rows={3}
          maxLength={1000}
          placeholder="Why is this work order being rejected?"
          className="mt-1.5 w-full rounded-lg border border-zinc-200 p-3 text-sm"
        />
        {actionError && <p className="mt-2 text-sm text-rose-600" role="alert">{actionError}</p>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => { setRejectOpen(false); setRejectNote(''); setActionError('') }} disabled={busy}>
            Cancel
          </Button>
          <Button variant="danger" onClick={() => decide('rejected', rejectNote)} disabled={busy}>
            {busy ? 'Saving…' : 'Reject work order'}
          </Button>
        </div>
      </Modal>
    </>
  )
}
