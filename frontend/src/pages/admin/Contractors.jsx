import { Plus } from 'lucide-react'
import { Card, PageHeader } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import Button from '../../components/ui/Button.jsx'
import { useApi } from '../../lib/useApi.js'

export default function Contractors() {
  // GET /admin/v1/contractors
  const { data: res, loading, error } = useApi('/admin/v1/contractors')
  const contractors = Array.isArray(res?.data) ? res.data : []

  return (
    <>
      <PageHeader title="The right team for every job." subtitle="Trusted local contractors, verified credentials and live availability.">
        <Button variant="secondary">Export directory</Button><Button icon={Plus}>Invite contractor</Button>
      </PageHeader>

      {loading && <p className="text-sm text-zinc-500">Loading contractors…</p>}
      {error && <p className="text-sm text-rose-600" role="alert">Couldn't load contractors: {error}</p>}

      {!loading && !error && contractors.length === 0 && (
        <Card className="text-center text-sm text-zinc-500">No contractors yet.</Card>
      )}

      {!loading && !error && contractors.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {contractors.map((c) => (
            <Card key={c.contractor_id}>
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-semibold">{c.vendor_name}</h2>
                <Badge tone={c.is_active ? 'emerald' : 'zinc'}>{c.is_active ? 'Active' : 'Inactive'}</Badge>
              </div>
              <p className="mb-3 mt-1 text-xs capitalize text-zinc-500">{c.trade}</p>
              <p className="text-sm">★ {Number(c.rating).toFixed(1)}</p>
              <p className="mb-4 mt-2 break-all text-xs text-zinc-500">{c.contact_email}</p>
              <Button variant="secondary" className="w-full">View profile</Button>
            </Card>
          ))}
        </div>
      )}
    </>
  )
}
