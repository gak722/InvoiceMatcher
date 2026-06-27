'use client';

const statusColors: Record<string, string> = {
  uploaded: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  processing: 'bg-blue-100 text-blue-800 border-blue-300',
  completed: 'bg-green-100 text-green-800 border-green-300',
  error: 'bg-red-100 text-red-800 border-red-300',
};

export default function StatusBadge({ status }: { status: string }) {
  const colors = statusColors[status] ?? 'bg-gray-100 text-gray-800 border-gray-300';
  return (
    <span
      className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${colors}`}
    >
      {status}
    </span>
  );
}
