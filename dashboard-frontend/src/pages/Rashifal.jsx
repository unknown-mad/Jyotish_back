import { useState, useEffect } from 'react';
import { apiGet } from '../api/client';

const PERIODS = [
  { value: 'daily', label: 'Daily', path: '/rashifal/today' },
  { value: 'weekly', label: 'Weekly', path: '/rashifal/weekly' },
  { value: 'monthly', label: 'Monthly', path: '/rashifal/monthly' },
  { value: 'yearly', label: 'Yearly', path: '/rashifal/yearly' },
];

function formatWeekRange(weekStart, weekEnd) {
  if (!weekStart || !weekEnd) return '';
  const fmt = (s) => {
    const d = new Date(s + 'T12:00:00');
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };
  return `${fmt(weekStart)} – ${fmt(weekEnd)}`;
}

function formatMonthRange(monthStart, monthEnd) {
  if (!monthStart || !monthEnd) return '';
  const fmt = (s) => {
    const d = new Date(s + 'T12:00:00');
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };
  return `${fmt(monthStart)} – ${fmt(monthEnd)}`;
}

function formatYearRange(yearStart, yearEnd) {
  if (!yearStart || !yearEnd) return '';
  const fmt = (s) => {
    const d = new Date(s + 'T12:00:00');
    return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
  };
  return `${fmt(yearStart)} – ${fmt(yearEnd)}`;
}

export default function Rashifal() {
  const [period, setPeriod] = useState('daily');
  const [list, setList] = useState([]);
  const [weekRange, setWeekRange] = useState('');
  const [monthRange, setMonthRange] = useState('');
  const [yearRange, setYearRange] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedSign, setSelectedSign] = useState(null);
  const [filter, setFilter] = useState('');

  const path = PERIODS.find((p) => p.value === period)?.path ?? '/rashifal/today';

  useEffect(() => {
    setLoading(true);
    setSelectedSign(null);
    setList([]);
    setWeekRange('');
    setMonthRange('');
    setYearRange('');
    apiGet(path)
      .then((data) => {
        if (!data || typeof data !== 'object') {
          setList([]);
          return;
        }
        if (period === 'weekly' && Array.isArray(data.items)) {
          setList(data.items);
          setWeekRange(formatWeekRange(data.week_start, data.week_end));
        } else if (period === 'monthly' && Array.isArray(data.items)) {
          setList(data.items);
          setMonthRange(formatMonthRange(data.month_start, data.month_end));
        } else if (period === 'yearly' && Array.isArray(data.items)) {
          setList(data.items);
          setYearRange(formatYearRange(data.year_start, data.year_end));
        } else if (Array.isArray(data)) {
          setList(data);
        } else {
          setList([]);
        }
      })
      .catch(() => setList([]))
      .finally(() => setLoading(false));
  }, [path, period]);

  const filtered = filter.trim()
    ? list.filter((r) => r.zodiac_sign.toLowerCase().includes(filter.toLowerCase()))
    : list;

  const title = period === 'weekly'
    ? "This Week's Rashifal"
    : period === 'monthly'
      ? "This Month's Rashifal"
      : period === 'yearly'
        ? "This Year's Rashifal"
        : "Today's Rashifal";
  const subtitle = period === 'weekly'
    ? (weekRange ? `Weekly horoscope for ${weekRange}.` : 'Weekly horoscope by zodiac sign.')
    : period === 'monthly'
      ? (monthRange ? `Monthly horoscope for ${monthRange}.` : 'Monthly horoscope by zodiac sign.')
      : period === 'yearly'
        ? (yearRange ? `Yearly horoscope for ${yearRange}.` : 'Yearly horoscope by zodiac sign.')
        : 'Daily horoscope by zodiac sign. Data from Vedika when API key is set, else stored/seed.';

  return (
    <div className="page">
      <h1>{title}</h1>
      <p className="page-desc">{subtitle}</p>
      {period === 'weekly' && weekRange && (
        <p className="rashifal-week-range">Week: {weekRange}</p>
      )}
      {period === 'monthly' && monthRange && (
        <p className="rashifal-week-range">Month: {monthRange}</p>
      )}
      {period === 'yearly' && yearRange && (
        <p className="rashifal-week-range">Year: {yearRange}</p>
      )}

      <div className="rashifal-toolbar">
        <div className="rashifal-tabs">
          {PERIODS.map((p) => (
            <button
              key={p.value}
              type="button"
              className={`btn-sm ${period === p.value ? 'active' : ''}`}
              onClick={() => setPeriod(p.value)}
            >
              {p.label}
            </button>
          ))}
        </div>
        <input
          type="text"
          placeholder="Filter by sign (e.g. Aries)"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="rashifal-filter"
        />
      </div>

      {loading && <p className="page-desc">Loading…</p>}

      {!loading && (
        <>
          <div className="rashifal-grid">
            {filtered.map((r) => (
              <div
                key={`${r.zodiac_sign}-${r.period || period}`}
                className={`card rashifal-card ${selectedSign && selectedSign !== r.zodiac_sign ? 'dimmed' : ''}`}
                onClick={() => setSelectedSign(selectedSign === r.zodiac_sign ? null : r.zodiac_sign)}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <h3 className="card-title">{r.zodiac_sign}</h3>
                  {r.period && <span className="card-period">{r.period}</span>}
                </div>
                {r.details && (selectedSign === r.zodiac_sign) ? (
                  <div className="rashifal-details">
                    {r.details.general && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">General</span>
                        <p className="card-prediction">{r.details.general}</p>
                      </div>
                    )}
                    {r.details.love && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Love</span>
                        <p className="card-prediction">{r.details.love}</p>
                      </div>
                    )}
                    {r.details.career && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Career</span>
                        <p className="card-prediction">{r.details.career}</p>
                      </div>
                    )}
                    {r.details.health && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Health</span>
                        <p className="card-prediction">{r.details.health}</p>
                      </div>
                    )}
                    {r.details.finance && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Finance</span>
                        <p className="card-prediction">{r.details.finance}</p>
                      </div>
                    )}
                    {r.details.advice && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Advice</span>
                        <p className="card-prediction">{r.details.advice}</p>
                      </div>
                    )}
                    {Array.isArray(r.details.key_dates) && r.details.key_dates.length > 0 && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Key dates</span>
                        <ul className="rashifal-list">
                          {r.details.key_dates.map((kd, i) => (
                            <li key={i}>
                              {typeof kd === 'object' && kd !== null && 'date' in kd && 'event' in kd
                                ? `${kd.date}: ${kd.event}` : String(kd)}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {Array.isArray(r.details.focus_areas) && r.details.focus_areas.length > 0 && (
                      <div className="rashifal-detail-block">
                        <span className="rashifal-detail-label">Focus areas</span>
                        <p className="card-prediction">{r.details.focus_areas.join(', ')}</p>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="card-prediction">
                    {selectedSign === r.zodiac_sign ? r.prediction : (r.prediction?.slice(0, 100) + (r.prediction?.length > 100 ? '…' : '')) || '—'}
                  </p>
                )}
                {(r.lucky_number || r.lucky_color || r.lucky_time) && (
                  <div className="rashifal-lucky">
                    {r.lucky_number && <span>Lucky number: {r.lucky_number}</span>}
                    {r.lucky_color && <span>Lucky color: {r.lucky_color}</span>}
                    {r.lucky_time && <span>Lucky time: {r.lucky_time}</span>}
                  </div>
                )}
                {r.source && <p className="rashifal-source">Source: {r.source}</p>}
              </div>
            ))}
          </div>
          {filtered.length === 0 && (
            <p className="rashifal-empty">No rashifal found. Try clearing the filter or refresh the page.</p>
          )}
        </>
      )}
    </div>
  );
}
