import { describe, it, expect } from 'vitest';
import { getFYForDate, getFYBounds, isDateInFY, filterByFY } from '@/utils/financialYear';

describe('Financial Year Utilities', () => {
  it('resolves Indian FY (Apr 1 -> Mar 31) correctly', () => {
    expect(getFYForDate(new Date('2025-03-31'))).toBe('2024-25');
    expect(getFYForDate(new Date('2025-04-01'))).toBe('2025-26');
    expect(getFYForDate(new Date('2026-12-29'))).toBe('2026-27');
  });

  it('computes inclusive start and exclusive end bounds', () => {
    const bounds = getFYBounds('2025-26');
    expect(bounds.start.getFullYear()).toBe(2025);
    expect(bounds.start.getMonth()).toBe(3); // April
    expect(bounds.start.getDate()).toBe(1);
    expect(bounds.endExclusive.getFullYear()).toBe(2026);
    expect(bounds.endExclusive.getMonth()).toBe(3);
    expect(bounds.endExclusive.getDate()).toBe(1);
  });

  it('filters records accurately by FY and allows ALL', () => {
    const items = [
      { id: 1, date: '2024-05-10' },
      { id: 2, date: '2025-04-01' },
      { id: 3, date: '2026-03-31' },
      { id: 4, date: '2026-04-01' },
    ];
    expect(filterByFY(items, (x) => x.date, '2025-26').map((x) => x.id)).toEqual([2, 3]);
    expect(filterByFY(items, (x) => x.date, 'ALL').map((x) => x.id)).toEqual([1, 2, 3, 4]);
    expect(isDateInFY('2025-04-01', '2025-26')).toBe(true);
    expect(isDateInFY('2026-04-01', '2025-26')).toBe(false);
  });
});
