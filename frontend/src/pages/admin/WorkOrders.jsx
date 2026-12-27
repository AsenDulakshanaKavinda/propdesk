import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, Plus } from 'lucide-react'
import { Card, PageHeader } from '../../components/ui/Card.jsx'
import DataTable from '../../components/DataTable.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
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
const tabs = ['All', ...Object.keys(STATUS_LABEL)]

const money = (n) => `$${Number(n ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
const shortId = (id) => String(id ?? '').slice(0, 8).toUpperCase()

export default function WorkOrders() {
  // GET /admin/v1/work-orders
  const { data: res, loading, error, reload } = useApi('/admin/v1/work-orders')
  const [tab, setTab] = useState('All')
  const [q, setQ] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [actionError, setActionError] = useState('')
  const [rejecting, setRejecting] = useState(null)
  const [rejectNote, setRejectNote] = useState('')

  const workOrders = useMemo(() => (Array.isArray(res?.data) ? res.data : []), [res])
  const rows = useMemo(
    () => workOrders.filter(
      (w) => (tab === 'All' || w.approval_status === tab)
        && `${w.order_id} ${w.issue_description}`.toLowerCase().includes(q.toLowerCase()),
    ),
    [workOrders, tab, q],
  )

  async function decide(order, decision, note) {
    setBusyId(order.order_id)
    setActionError('')
    try {
      await api(`/admin/v1/work-orders/${order.order_id}/decision`, {
        method: 'POST',
        body: { decision, ...(note?.trim() ? { note: note.trim() } : {}) },
      })
      setRejecting(null)
      setRejectNote('')
      reload()
    } catch (e) {
      setActionError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const columns = [
    {
      key: 'issue',
      label: 'Issue / order',
      render: (r) => (
        <Link to={`/admin/work-orders/${r.order_id}`} className="block hover:text-indigo-600">
          <p className="font-medium">{r.issue_description}</p>
          <p className="font-mono text-xs text-zinc-500">{shortId(r.order_id)}</p>
        </Link>
      ),
    },
    { key: 'cost', label: 'Estimate', render: (r) => money(r.estimated_cost) },
    {
      key: 'status',
      label: 'Status',
      render: (r) => (
        <>
          <Badge tone={STATUS_TONE[r.approval_status]}>
            {STATUS_LABEL[r.approval_status] ?? r.approval_status}
          </Badge>
          {r.approval_note && <p className="mt-1 max-w-56 text-xs text-zinc-500">{r.approval_note}</p>}
        </>
      ),
    },
    {
      key: 'contractor',
      label: 'Contractor',
      render: (r) => (r.contractor_id ? shortId(r.contractor_id) : <span className="text-zinc-400">Unassigned</span>),
    },
    {
      key: 'created',
      label: 'Created',
      render: (r) => (r.created_at ? new Date(r.created_at).toLocaleString() : '—'),
    },
    {
      key: 'actions',
      label: 'Actions',
      render: (r) => (r.approval_status === 'pending_approval' ? (
        <div className="flex gap-2">
          <Button
            className="h-8 px-3"
            disabled={busyId === r.order_id}
            onClick={() => decide(r, 'approved')}
          >
            {busyId === r.order_id ? 'Saving…' : 'Approve'}
          </Button>
          <Button
            variant="danger"
            className="h-8 px-3"
            disabled={busyId === r.order_id}
            onClick={() => { setRejecting(r); setRejectNote(''); setActionError('') }}
          >
            Reject
          </Button>
        </div>
      ) : <span className="text-zinc-400">—</span>),
    },
  ]

  return (
    <>
      <PageHeader title="Every issue, accounted for." subtitle="Prioritize your portfolio’s maintenance from intake to resolution.">
        <Button variant="secondary">Export</Button>
        <Button icon={Plus}>Create work order</Button>
      </PageHeader>
      <nav className="mb-4 flex flex-wrap gap-5 border-b border-zinc-200">
        {tabs.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 pb-3 text-sm ${tab === t ? 'border-indigo-600 font-medium text-indigo-600' : 'border-transparent text-zinc-500'}`}
          >
            {STATUS_LABEL[t] ?? t}
          </button>
        ))}
      </nav>
      {actionError && (
        <p className="mb-4 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700" role="alert">
          {actionError}
        </p>
      )}
      <Card className="p-0">
        <div className="relative p-4">
          <Search size={16} className="absolute left-7 top-7 text-zinc-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Order ID or issue…"
            className="h-10 w-full max-w-sm rounded-lg border border-zinc-200 pl-9 pr-3 text-sm"
          />
        </div>
        {loading && <p className="px-4 pb-4 text-sm text-zinc-500">Loading work orders…</p>}
        {error && <p className="px-4 pb-4 text-sm text-rose-600" role="alert">Couldn't load work orders: {error}</p>}
        {!loading && !error && <DataTable columns={columns} rows={rows} />}
      </Card>

      {rejecting && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-zinc-900/40 p-4" role="dialog" aria-modal="true" aria-labelledby="reject-title">
          <div className="w-full max-w-md rounded-xl bg-white p-5 shadow-xl">
            <h2 id="reject-title" className="text-base font-semibold">Reject work order?</h2>
            <p className="mt-1 text-sm text-zinc-500">
              {shortId(rejecting.order_id)} · {rejecting.issue_description}
            </p>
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
              <Button variant="secondary" onClick={() => { setRejecting(null); setRejectNote(''); setActionError('') }} disabled={busyId === rejecting.order_id}>
                Cancel
              </Button>
              <Button variant="danger" onClick={() => decide(rejecting, 'rejected', rejectNote)} disabled={busyId === rejecting.order_id}>
                {busyId === rejecting.order_id ? 'Saving…' : 'Reject work order'}
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
