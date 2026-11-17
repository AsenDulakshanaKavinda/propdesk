import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, Plus } from 'lucide-react'
import { Card, StatCard, PageHeader } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import Modal from '../../components/ui/Modal.jsx'
import { api } from '../../lib/api.js'
import { useApi } from '../../lib/useApi.js'

const money = (n) => `$${Number(n ?? 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`
const pad = (n) => (n == null ? '—' : String(n).padStart(2, '0'))

export default function Overview() {
  // GET /admin/v1/overview/stats
  const stats = useApi('/admin/v1/overview/stats')
  // GET /admin/v1/work-orders?approval_status=pending_approval
  const queue = useApi('/admin/v1/work-orders?approval_status=pending_approval')

  const s = stats.data?.data ?? {}
  const orders = queue.data?.data ?? []

  const [confirm, setConfirm] = useState(null)
  const [approving, setApproving] = useState(false)
  const [approveError, setApproveError] = useState('')

  const closeModal = () => { setConfirm(null); setApproveError('') }

  const approve = async () => {
    setApproving(true)
    setApproveError('')
    try {
      // POST /admin/v1/work-orders/{order_id}/approve  (no body)
      await api(`/admin/v1/work-orders/${confirm.order_id}/approve`, { method: 'POST' })
      closeModal()
      queue.reload() // refetch instead of editing local state, so the UI matches the database
      stats.reload()
    } catch (err) {
      setApproveError(err.message) // e.g. 409 "Work order is not awaiting approval"
    } finally {
      setApproving(false)
    }
  }

  return (
    <>
      <PageHeader title="Maintenance, in motion." subtitle="A clear view of every issue. A confident next step for every team.">
        <Button variant="secondary">Export report</Button>
        <Button icon={Plus}>Create work order</Button>
      </PageHeader>

      {stats.error && <p className="mb-4 text-sm text-rose-600" role="alert">Couldn’t load stats: {stats.error}</p>}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Pending approvals" value={stats.loading ? '…' : pad(s.pending_approvals)} note="Need attention today" tone="text-amber-700" />
        <StatCard label="Active dispatches" value={stats.loading ? '…' : s.active_dispatches ?? '—'} note="Currently dispatched" />
        <StatCard label="Avg resolution time" value={s.avg_resolution_hours != null ? `${s.avg_resolution_hours}h` : '—'} note="Last 30 days" tone="text-emerald-700" />
        <StatCard label="SLA breaches" value={pad(s.sla_breaches)} note="Require escalation" tone="text-rose-600" />
      </div>

      <h2 className="mb-1 mt-8 text-base font-semibold">Approval queue</h2>
      <p className="mb-3 text-sm text-zinc-500">Human oversight for critical issues or estimates over $500</p>

      {queue.loading && <p className="text-sm text-zinc-500">Loading approval queue…</p>}
      {queue.error && <p className="text-sm text-rose-600" role="alert">Couldn’t load the queue: {queue.error}</p>}

      <div className="grid gap-4 lg:grid-cols-2">
        {!queue.loading && !queue.error && orders.length === 0 && (
          <Card className="text-center text-sm text-zinc-500 lg:col-span-2">You’re all caught up. No dispatches need approval.</Card>
        )}

        {orders.map((w) => (
          <Card key={w.order_id}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs text-zinc-500">
                {w.created_by === 'ai' && <Badge tone="indigo">AI draft</Badge>}
                {w.order_id}{w.category && <> / {w.category}</>}
              </div>
              <span className="text-xl font-semibold">{money(w.estimated_cost)}</span>
            </div>

            <Link to={`/admin/work-orders/${w.order_id}`} className="mt-3 block text-base font-semibold hover:text-indigo-600">
              {w.issue_description}
            </Link>
            <p className="text-sm text-zinc-500">Unit {w.unit_number}</p>

            {w.ai_rationale && (
              <p className="mt-3 flex items-start gap-2 rounded-lg bg-indigo-50 p-3 text-xs text-indigo-700">
                <Sparkles size={14} className="mt-0.5 shrink-0" /> {w.ai_rationale}
              </p>
            )}

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-medium">{w.contractor_name ?? 'No contractor assigned'}</p>
                {w.contractor_rating != null && <p className="text-xs text-zinc-500">★ {w.contractor_rating}</p>}
              </div>
              <div className="flex gap-2">
                <Link to={`/admin/work-orders/${w.order_id}`}><Button variant="secondary">Reject & override</Button></Link>
                <Button onClick={() => setConfirm(w)} disabled={!w.contractor_id}>Approve dispatch</Button>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Modal open={!!confirm} title="Approve this dispatch?" onClose={closeModal}>
        <p className="text-sm text-zinc-600">The contractor and the tenant will be notified with the visit details.</p>
        <p className="mt-3 text-sm font-medium">
          {confirm?.order_id} · {confirm?.contractor_name} · {money(confirm?.estimated_cost)}
        </p>
        {approveError && <p className="mt-3 text-sm text-rose-600" role="alert">{approveError}</p>}
        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={closeModal}>Cancel</Button>
          <Button onClick={approve} disabled={approving}>{approving ? 'Approving…' : 'Confirm dispatch'}</Button>
        </div>
      </Modal>
    </>
  )
}