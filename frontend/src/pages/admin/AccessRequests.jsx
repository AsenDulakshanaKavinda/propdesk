import { useMemo, useState } from 'react'
import { Check, X } from 'lucide-react'
import { Card, PageHeader } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import Modal from '../../components/ui/Modal.jsx'
import { Field, Select } from '../../components/ui/Field.jsx'
import { api } from '../../lib/api.js'
import { useApi } from '../../lib/useApi.js'

const TABS = ['Pending', 'Approved', 'Rejected', 'All']
const STATUS_TONE = { pending: 'amber', approved: 'emerald', rejected: 'rose' }
const STATUS_LABEL = { pending: 'Pending', approved: 'Approved', rejected: 'Rejected' }

export default function AccessRequests() {
  // GET /admin/v1/register-request/all-register-request
  const { data: res, loading, error, reload } = useApi('/admin/v1/register-request/all-register-request')
  const [tab, setTab] = useState('Pending')

  const requests = useMemo(() => {
    const list = Array.isArray(res?.data) ? res.data : []
    return [...list].sort((a, b) => new Date(b.requested_at ?? 0) - new Date(a.requested_at ?? 0))
  }, [res])

  const counts = useMemo(() => requests.reduce((acc, r) => {
    acc[r.status] = (acc[r.status] ?? 0) + 1
    return acc
  }, {}), [requests])

  const visible = requests.filter((r) => tab === 'All' || r.status === tab.toLowerCase())

  const [decision, setDecision] = useState(null) // { request, kind: 'approve' | 'reject' }
  const [role, setRole] = useState('tenant')
  const [submitting, setSubmitting] = useState(false)
  const [actionError, setActionError] = useState('')

  const openDecision = (request, kind) => {
    setRole('tenant')
    setActionError('')
    setDecision({ request, kind })
  }
  const closeDecision = () => { setDecision(null); setActionError('') }

  const confirm = async () => {
    setSubmitting(true)
    setActionError('')
    try {
      // PATCH /admin/v1/register-request/disposition
      // Backend requires role and permission even for a rejection, so we always send them.
      await api('/admin/v1/register-request/disposition', {
        method: 'PATCH',
        body: {
          request_id: decision.request.request_id,
          status: decision.kind === 'approve' ? 'approved' : 'rejected',
          role,
          permission: role,
        },
      })
      closeDecision()
      reload()
    } catch (err) {
      setActionError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <>
      <PageHeader title="Who's moving in?" subtitle="Review resident access requests and approve or reject them." />

      {error && <p className="mb-4 text-sm text-rose-600" role="alert">Couldn't load requests: {error}</p>}

      <nav className="mb-4 flex flex-wrap gap-5 border-b border-zinc-200">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 pb-3 text-sm ${tab === t ? 'border-indigo-600 font-medium text-indigo-600' : 'border-transparent text-zinc-500'}`}
          >
            {t}{t !== 'All' && counts[t.toLowerCase()] ? ` (${counts[t.toLowerCase()]})` : ''}
          </button>
        ))}
      </nav>

      {loading && <p className="text-sm text-zinc-500">Loading requests…</p>}

      {!loading && !error && visible.length === 0 && (
        <Card className="text-center text-sm text-zinc-500">No {tab === 'All' ? '' : tab.toLowerCase()} access requests.</Card>
      )}

      {!loading && !error && visible.length > 0 && (
        <div className="space-y-3">
          {visible.map((r) => (
            <Card key={r.request_id} className="flex flex-wrap items-center justify-between gap-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-semibold">{r.name}</h2>
                  <Badge tone={STATUS_TONE[r.status]}>{STATUS_LABEL[r.status] ?? r.status}</Badge>
                </div>
                <p className="mt-1 break-all text-sm text-zinc-600">{r.email}</p>
                <p className="mt-1 text-xs text-zinc-500">
                  {r.property} · Unit {r.unit}
                  {r.requested_at && <> · Requested {new Date(r.requested_at).toLocaleString()}</>}
                </p>
                <p className="mt-1 font-mono text-[11px] text-zinc-400">{r.request_id}</p>
              </div>

              {r.status === 'pending' && (
                <div className="flex gap-2">
                  <Button variant="secondary" icon={X} onClick={() => openDecision(r, 'reject')}>Reject</Button>
                  <Button icon={Check} onClick={() => openDecision(r, 'approve')}>Approve</Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={!!decision}
        title={decision?.kind === 'approve' ? 'Approve this request?' : 'Reject this request?'}
        onClose={closeDecision}
      >
        {decision?.kind === 'approve' ? (
          <p className="text-sm text-zinc-600">
            A user account will be created for <b>{decision.request.name}</b> ({decision.request.email}).
          </p>
        ) : (
          <p className="text-sm text-zinc-600">
            <b>{decision?.request.name}</b> won't be given access to {decision?.request.property}. This can't be undone from this screen.
          </p>
        )}

        {decision?.kind === 'approve' && (
          <div className="mt-4">
            <Field label="Account role">
              <Select value={role} onChange={(e) => setRole(e.target.value)} options={['tenant', 'admin']} />
            </Field>
            <p className="mt-1.5 text-xs text-zinc-500">Tenant = resident portal access. Admin = property team access.</p>
          </div>
        )}

        {actionError && <p className="mt-3 text-sm text-rose-600" role="alert">{actionError}</p>}

        <div className="mt-5 flex justify-end gap-2">
          <Button variant="secondary" onClick={closeDecision}>Cancel</Button>
          <Button
            variant={decision?.kind === 'reject' ? 'danger' : 'primary'}
            onClick={confirm}
            disabled={submitting}
          >
            {submitting ? 'Saving…' : decision?.kind === 'reject' ? 'Reject request' : 'Approve & create user'}
          </Button>
        </div>
      </Modal>
    </>
  )
}
