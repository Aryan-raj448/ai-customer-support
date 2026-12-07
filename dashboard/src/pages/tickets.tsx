import { useEffect, useState } from "react"
import { StatusBadge } from "@/components/status-badge"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { api } from "@/lib/api"
import { formatDate, type Message, type Ticket } from "@/lib/types"

export function TicketsPage() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [selected, setSelected] = useState<Ticket | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [error, setError] = useState("")

  useEffect(() => {
    api<Ticket[]>("/tickets")
      .then(setTickets)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load tickets")
      })
  }, [])

  async function open(ticket: Ticket) {
    setSelected(ticket)
    setError("")
    try {
      setMessages(await api<Message[]>(`/tickets/${ticket.id}/messages`))
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load messages")
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <div tabIndex={0} role="region" aria-label="Support tickets" className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead scope="col">Subject</TableHead>
                <TableHead scope="col">Customer</TableHead>
                <TableHead scope="col">Category</TableHead>
                <TableHead scope="col">Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {tickets.map((ticket) => {
                const isSelected = ticket.id === selected?.id
                return (
                  <TableRow
                    key={ticket.id}
                    data-state={isSelected ? "selected" : undefined}
                  >
                    <TableCell className="max-w-48 truncate">
                      <button
                        type="button"
                        onClick={() => open(ticket)}
                        aria-current={isSelected ? "true" : undefined}
                        className="w-full truncate text-left underline-offset-4 hover:underline focus-visible:underline"
                      >
                        {ticket.subject || "(No subject)"}
                      </button>
                    </TableCell>
                    <TableCell>{ticket.customer_email}</TableCell>
                    <TableCell>{ticket.category}</TableCell>
                    <TableCell>
                      <StatusBadge status={ticket.status} />
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </div>

        {selected ? (
          <section aria-label="Ticket conversation" className="flex flex-col gap-3">
            <h2 className="font-medium">{selected.subject || "(No subject)"}</h2>
            {selected.proposed_action && (
              <p className="text-sm">Proposed action: {selected.proposed_action}</p>
            )}
            {messages.map((message) => (
              <div
                key={message.id}
                className={
                  message.direction === "out"
                    ? "ml-10 rounded-lg bg-primary p-3 text-primary-foreground"
                    : "mr-10 rounded-lg border p-3"
                }
              >
                <p className="mb-1 text-xs opacity-70">
                  {message.from_address}, {formatDate(message.created_at)}
                </p>
                <p className="whitespace-pre-wrap text-sm">{message.body}</p>
              </div>
            ))}
          </section>
        ) : (
          <p className="text-sm text-muted-foreground">Select a ticket to read the conversation.</p>
        )}
      </div>
    </div>
  )
}
