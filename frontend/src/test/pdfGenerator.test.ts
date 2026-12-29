import { describe, it, expect } from 'vitest';
import { sanitizeWinAnsi } from '@/utils/pdfGenerator';

describe('pdfGenerator WinAnsi sanitization', () => {
  it('replaces rupee symbols, dashes, smart quotes, newlines, and non-ASCII safely', () => {
    const input = 'SALARY ₹25,000 — “Test”\nLine2 🏦';
    const out = sanitizeWinAnsi(input);
    expect(out).toBe('SALARY Rs.25,000 - "Test" Line2');
    // Ensure only printable ASCII remains (WinAnsi safe)
    expect(/^[\x20-\x7E]*$/.test(out)).toBe(true);
  });

  it('preserves normal beneficiary names and narration', () => {
    expect(sanitizeWinAnsi('VRUTIKUMARI DHANSUKHLAL MAHYAVANSI')).toBe(
      'VRUTIKUMARI DHANSUKHLAL MAHYAVANSI'
    );
  });
});
