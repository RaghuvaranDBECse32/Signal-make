import { pct } from '@/lib/format';
import type { Analytics } from '@/lib/types';
import { EmptyState } from './States';

const SEV = { High: 'neg', Medium: 'warn', Low: 'neu' } as const;

export function IssuesTable({ issues }: { issues: Analytics['issues'] }) {
  if (issues.length === 0)
    return <EmptyState title="No recurring complaint themes found">Negative reviews did not match any known theme. Read the Reviews page for other issues.</EmptyState>;
  return (
    <div className="table-wrap">
      <table>
        <caption>Prioritised complaints</caption>
        <thead>
          <tr>
            <th scope="col">Issue</th><th scope="col" className="num">Mentions</th><th scope="col">Severity</th>
            <th scope="col" className="num">Share of negative</th><th scope="col" className="num">Priority</th>
          </tr>
        </thead>
        <tbody>
          {issues.map((i) => (
            <tr key={i.issue}>
              <th scope="row">{i.issue}</th>
              <td className="num">{i.frequency}</td>
              <td><span className={`badge ${SEV[i.severity_label]}`}>{i.severity_label}</span></td>
              <td className="num">{pct(i.share_of_negative)}</td>
              <td className="num">{i.priority.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
