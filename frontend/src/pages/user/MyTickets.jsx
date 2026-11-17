import { Check, Clock } from 'lucide-react'
import { Card } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import { useApi } from '../../lib/useApi.js'

const STEPS = ['Submitted', 'Triage', 'Dispatched', 'Completed']
// DB status -> index of the current step
const STEP = { pending_approval: 1, rejected: 1, approved: 2, dispatched: 2, completed: 3 }
const LABEL = { pending_approval: 'Awaiting approval', rejected: 'Under review', approved: 'Scheduled', dispatched: 'Dispatched', completed: 'Completed' }

export default function MyTickets() {
  const { data: res, loading, error } = useApi('/tenant/v1/my-tickets')
  const tickets = res?.data ?? []

  if (loading) return <p className="text-sm text-zinc-500">Loading your tickets…</p>
  if (error) return <p className="text-sm text-rose-600" role="alert">{error}</p>
  if (tickets.length === 0) return <Card className="text-center text-sm text-zinc-500">You’re all caught up. No open maintenance requests for this unit.</Card>

  return (
    <div className="space-y-4">
      {tickets.map((t) => {
        const step = STEP[t.status] ?? 1
        return (
          <Card key={t.order_id}>
            <div className="mb-2 flex items-center gap-2 text-xs text-zinc-500">
              <Badge>{LABEL[t.status] ?? t.status}</Badge>{t.order_id} · {t.category}
            </div>
            <h2 className="text-lg font-semibold">{t.issue_description}</h2>
            <p className="mb-3 text-sm text-zinc-500">Submitted {new Date(t.created_at).toLocaleString()}</p>
            {t.visit_window
              ? <p className="mb-4 rounded-lg bg-indigo-50 p-3 text-sm text-indigo-700">Your visit is scheduled: {t.visit_window} · {t.contractor_name}</p>
              : <p className="mb-4 text-sm text-zinc-500">Your property manager is reviewing the repair.</p>}
            <ol className="space-y-3">
              {STEPS.map((s, i) => (
                <li key={s} className="flex items-center gap-3 text-sm">
                  <span className={`grid h-6 w-6 place-items-center rounded-full ${i < step ? 'bg-indigo-600 text-white' : i === step ? 'border-2 border-indigo-600 text-indigo-600' : 'border border-zinc-300'}`}>
                    {i < step ? <Check size={14} /> : i === step ? <Clock size={12} /> : null}
                  </span>
                  <span className={i > step ? 'text-zinc-400' : ''}>{s}</span>
                </li>
              ))}
            </ol>
          </Card>
        )
      })}
    </div>
  )
}