import { Card } from "../components/ui/Card";
import { Table, type TableColumn } from "../components/ui/Table";
import { Badge, type BadgeTone } from "../components/ui/Badge";
import { Input } from "../components/ui/Input";
import { Button } from "../components/ui/Button";

interface SampleTransaction {
  id: string;
  merchant: string;
  channel: string;
  amount: string;
  score: number;
  decision: "APPROVE" | "REVIEW" | "BLOCK";
}

const sampleData: SampleTransaction[] = [
  {
    id: "TXN-90412",
    merchant: "Northstar Cloud Services",
    channel: "CARD_ONLINE",
    amount: "$249.00",
    score: 12,
    decision: "APPROVE",
  },
  {
    id: "TXN-90413",
    merchant: "Apex Electronics Ltd",
    channel: "CARD_ONLINE",
    amount: "$1,890.50",
    score: 64,
    decision: "REVIEW",
  },
  {
    id: "TXN-90414",
    merchant: "Global Digital Exchange",
    channel: "BANK_TRANSFER",
    amount: "$4,500.00",
    score: 91,
    decision: "BLOCK",
  },
];

const decisionTone: Record<SampleTransaction["decision"], BadgeTone> = {
  APPROVE: "low",
  REVIEW: "medium",
  BLOCK: "high",
};

const columns: TableColumn<SampleTransaction>[] = [
  {
    key: "id",
    header: "Transaction ID",
    render: (row) => (
      <span className="font-mono text-xs font-medium">{row.id}</span>
    ),
  },
  {
    key: "merchant",
    header: "Merchant",
    render: (row) => row.merchant,
  },
  {
    key: "channel",
    header: "Channel",
    render: (row) => (
      <span className="font-mono text-xs text-textSecondary">
        {row.channel}
      </span>
    ),
  },
  {
    key: "amount",
    header: "Amount",
    align: "right",
    render: (row) => <span className="tabular-nums font-medium">{row.amount}</span>,
  },
  {
    key: "score",
    header: "Risk Score",
    align: "right",
    render: (row) => <span className="font-mono tabular-nums">{row.score}/100</span>,
  },
  {
    key: "decision",
    header: "Decision",
    render: (row) => (
      <Badge tone={decisionTone[row.decision]}>{row.decision}</Badge>
    ),
  },
];

export function TransactionsPage() {
  return (
    <div className="space-y-6">
      <Card
        title="Transaction Monitoring Queue (Foundation Preview)"
        subtitle="Static layout preview — live database records will be wired in Phase 2 & Phase 4."
        actions={<Button size="sm">Export CSV</Button>}
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-5">
          <Input
            label="Search Transaction ID"
            placeholder="e.g. TXN-90412"
          />
          <Input label="Merchant Filter" placeholder="All merchants" />
          <div className="flex items-end">
            <Button variant="secondary" className="w-full md:w-auto">
              Apply Filters
            </Button>
          </div>
        </div>

        <Table
          columns={columns}
          data={sampleData}
          keyExtractor={(row) => row.id}
        />
      </Card>
    </div>
  );
}
