import React, { useMemo, useState } from 'react';
import { Atom, Calculator, Check, Copy, ArrowLeftRight, X } from 'lucide-react';
import { PERIODIC_ELEMENTS_20, SCIENTIFIC_CONSTANTS } from '../../constants/stemConstants';
import { evaluateMathExpression } from '../../utils/safeMathEval';

const TOOL_TABS = [
  { id: 'calc', label: 'Máy tính Khoa học', Icon: Calculator },
  { id: 'units', label: 'Đổi Đơn vị', Icon: ArrowLeftRight },
  { id: 'periodic', label: 'Hằng số & Bảng Tuần hoàn', Icon: Atom },
];

const QUICK_KEYS = [
  ['sin(', 'cos(', 'tan(', 'sqrt('],
  ['7', '8', '9', '/'],
  ['4', '5', '6', '*'],
  ['1', '2', '3', '-'],
  ['0', '.', '^', '+'],
  ['(', ')', 'pi', 'log('],
];

const UNIT_CONVERTERS = [
  {
    id: 'speed',
    label: 'Vận tốc',
    fromUnit: 'm/s',
    toUnit: 'km/h',
    forward: (v) => v * 3.6,
    backward: (v) => v / 3.6,
  },
  {
    id: 'angle',
    label: 'Góc lượng giác',
    fromUnit: 'độ (°)',
    toUnit: 'radian',
    forward: (v) => (v * Math.PI) / 180,
    backward: (v) => (v * 180) / Math.PI,
  },
  {
    id: 'temp',
    label: 'Nhiệt độ',
    fromUnit: '°C',
    toUnit: 'Kelvin (K)',
    forward: (v) => v + 273.15,
    backward: (v) => v - 273.15,
  },
  {
    id: 'energy',
    label: 'Năng lượng',
    fromUnit: 'Joule (J)',
    toUnit: 'calo (cal)',
    forward: (v) => v / 4.184,
    backward: (v) => v * 4.184,
  },
  {
    id: 'astro',
    label: 'Khoảng cách Thiên văn',
    fromUnit: 'AU',
    toUnit: 'triệu km',
    forward: (v) => v * 149.598,
    backward: (v) => v / 149.598,
  },
];

export default function StemToolkitModal({ open, onClose }) {
  const [tab, setTab] = useState('calc');
  const [expr, setExpr] = useState('20^2 * sin(2*45) / 9.8');
  const [calcResult, setCalcResult] = useState(null);
  const [calcError, setCalcError] = useState('');
  const [history, setHistory] = useState([]);

  const [convId, setConvId] = useState('speed');
  const [convVal, setConvVal] = useState('10');
  const [reverseDir, setReverseDir] = useState(false);

  const [selectedEl, setSelectedEl] = useState(PERIODIC_ELEMENTS_20[5]); // Cacbon mặc định
  const [copiedKey, setCopiedKey] = useState('');

  const activeConv = useMemo(
    () => UNIT_CONVERTERS.find((c) => c.id === convId) || UNIT_CONVERTERS[0],
    [convId]
  );

  const convertedOutput = useMemo(() => {
    const num = parseFloat(String(convVal).replace(',', '.'));
    if (!Number.isFinite(num)) return '—';
    const out = reverseDir ? activeConv.backward(num) : activeConv.forward(num);
    return Number(out.toPrecision(6)).toString();
  }, [convVal, activeConv, reverseDir]);

  if (!open) return null;

  const handleCompute = (e) => {
    e?.preventDefault();
    setCalcError('');
    try {
      const val = evaluateMathExpression(expr);
      setCalcResult(val);
      setHistory((prev) => [{ expr, val }, ...prev.slice(0, 4)]);
    } catch (err) {
      setCalcResult(null);
      setCalcError(err.message || 'Biểu thức chưa hợp lệ.');
    }
  };

  const handleCopy = (key, text) => {
    navigator.clipboard?.writeText(String(text)).catch(() => {});
    setCopiedKey(key);
    window.setTimeout(() => setCopiedKey(''), 1400);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Bộ Công cụ Tính toán STEM"
      className="no-print fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl bg-surface border border-borderline rounded-[10px] shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-3.5 border-b border-borderline flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Calculator size={18} strokeWidth={1.75} className="text-primary" />
            <h2 className="font-heading text-[16px] font-bold text-ink">
              Bộ Công cụ Khoa học STEM
            </h2>
            <kbd className="hidden sm:inline px-1.5 py-0.5 text-[10px] font-mono bg-subtle border border-borderline rounded text-ink-muted">
              Alt + C
            </kbd>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng bộ công cụ STEM"
            className="p-1.5 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle"
          >
            <X size={17} strokeWidth={1.75} />
          </button>
        </div>

        {/* Thanh 3 Tab */}
        <div className="px-5 pt-3 border-b border-borderline flex items-center gap-1 bg-subtle/50">
          {TOOL_TABS.map((t) => {
            const IconComp = t.Icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 px-3 py-2 text-[12.5px] font-semibold border-b-2 transition duration-150 ${
                  active
                    ? 'border-primary text-primary bg-surface rounded-t-lg'
                    : 'border-transparent text-ink-secondary hover:text-ink'
                }`}
              >
                <IconComp size={14} strokeWidth={1.75} />
                <span>{t.label}</span>
              </button>
            );
          })}
        </div>

        <div className="p-5 max-h-[75vh] overflow-y-auto">
          {/* TAB 1: Máy tính khoa học Shunting-yard an toàn */}
          {tab === 'calc' && (
            <div className="space-y-4">
              <form onSubmit={handleCompute} className="space-y-2.5">
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={expr}
                    onChange={(e) => setExpr(e.target.value)}
                    placeholder="Ví dụ: sqrt(2 * 9.8 * 15) hoặc -log(0.01)"
                    className="flex-1 px-3.5 py-2.5 rounded-[10px] border border-borderline font-mono text-[14px] text-ink"
                  />
                  <button
                    type="submit"
                    className="px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold transition duration-150"
                  >
                    Tính (=)
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setExpr('');
                      setCalcResult(null);
                      setCalcError('');
                    }}
                    className="px-3 py-2.5 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-semibold text-ink-secondary"
                  >
                    Xóa
                  </button>
                </div>

                {calcError && (
                  <p className="text-[12.5px] text-danger font-medium">{calcError}</p>
                )}

                {calcResult !== null && (
                  <div className="p-3 rounded-[10px] bg-subtle border border-borderline flex items-center justify-between gap-3">
                    <div>
                      <span className="text-[11px] text-ink-muted block">Kết quả (góc theo độ °)</span>
                      <span className="font-mono text-[20px] font-bold text-primary tabular-nums">
                        {calcResult}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleCopy('calc-res', calcResult)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink"
                    >
                      {copiedKey === 'calc-res' ? (
                        <Check size={14} className="text-success" />
                      ) : (
                        <Copy size={14} />
                      )}
                      <span>{copiedKey === 'calc-res' ? 'Đã chép' : 'Sao chép'}</span>
                    </button>
                  </div>
                )}
              </form>

              <div className="grid grid-cols-4 gap-1.5">
                {QUICK_KEYS.flat().map((k) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setExpr((prev) => `${prev}${k}`)}
                    className="py-2 rounded-lg border border-borderline bg-subtle/70 hover:bg-subtle font-mono text-[13px] font-semibold text-ink transition duration-150"
                  >
                    {k}
                  </button>
                ))}
              </div>

              {history.length > 0 && (
                <div className="pt-2 border-t border-bordersubtle space-y-1">
                  <p className="text-[11.5px] font-semibold text-ink-muted">Phép tính gần đây</p>
                  {history.map((item, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setExpr(item.expr)}
                      className="w-full text-left px-2.5 py-1.5 rounded-lg hover:bg-subtle flex items-center justify-between text-[12px] font-mono"
                    >
                      <span className="text-ink-secondary truncate">{item.expr}</span>
                      <span className="font-bold text-ink tabular-nums">= {item.val}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* TAB 2: Chuyển đổi đơn vị khoa học */}
          {tab === 'units' && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {UNIT_CONVERTERS.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => {
                      setConvId(c.id);
                      setReverseDir(false);
                    }}
                    className={`px-3 py-1.5 rounded-lg border text-[12.5px] font-semibold transition duration-150 ${
                      convId === c.id
                        ? 'bg-primary-solid text-white border-transparent'
                        : 'bg-subtle text-ink-secondary border-borderline hover:text-ink'
                    }`}
                  >
                    {c.label}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-11 gap-3 items-end">
                <div className="sm:col-span-5 space-y-1">
                  <label className="block text-[12px] font-semibold text-ink-secondary">
                    Giá trị ({reverseDir ? activeConv.toUnit : activeConv.fromUnit})
                  </label>
                  <input
                    type="text"
                    value={convVal}
                    onChange={(e) => setConvVal(e.target.value)}
                    className="w-full px-3 py-2.5 rounded-[10px] border border-borderline font-mono text-[15px] text-ink"
                  />
                </div>
                <div className="sm:col-span-1 flex justify-center">
                  <button
                    type="button"
                    onClick={() => setReverseDir((d) => !d)}
                    title="Đảo chiều chuyển đổi"
                    className="p-2.5 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-ink"
                  >
                    <ArrowLeftRight size={16} strokeWidth={1.75} />
                  </button>
                </div>
                <div className="sm:col-span-5 space-y-1">
                  <span className="block text-[12px] font-semibold text-ink-secondary">
                    Kết quả ({reverseDir ? activeConv.fromUnit : activeConv.toUnit})
                  </span>
                  <div className="px-3 py-2.5 rounded-[10px] border border-borderline bg-subtle font-mono text-[15px] font-bold text-primary tabular-nums flex items-center justify-between">
                    <span>{convertedOutput}</span>
                    <button
                      type="button"
                      onClick={() => handleCopy('unit-res', convertedOutput)}
                      className="text-ink-muted hover:text-ink"
                      aria-label="Sao chép kết quả đổi đơn vị"
                    >
                      {copiedKey === 'unit-res' ? (
                        <Check size={14} className="text-success" />
                      ) : (
                        <Copy size={14} />
                      )}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 3: Bảng Hằng số & 20 Nguyên tố Phổ thông */}
          {tab === 'periodic' && (
            <div className="space-y-5">
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <p className="text-[12.5px] font-bold text-ink">
                    20 Nguyên tố Hóa học Phổ thông (nhấp để xem & sao chép)
                  </p>
                  {selectedEl && (
                    <button
                      type="button"
                      onClick={() => handleCopy(`el-${selectedEl.z}`, selectedEl.mass)}
                      className="text-[11.5px] font-mono font-semibold text-primary hover:underline inline-flex items-center gap-1"
                    >
                      {copiedKey === `el-${selectedEl.z}` ? <Check size={13} /> : <Copy size={13} />}
                      <span>
                        {selectedEl.sym} = {selectedEl.mass} g/mol
                      </span>
                    </button>
                  )}
                </div>

                <div className="grid grid-cols-5 sm:grid-cols-10 gap-1.5">
                  {PERIODIC_ELEMENTS_20.map((el) => {
                    const active = selectedEl?.z === el.z;
                    return (
                      <button
                        key={el.z}
                        type="button"
                        onClick={() => setSelectedEl(el)}
                        className={`p-1.5 rounded-lg border text-center transition duration-150 ${
                          active
                            ? 'bg-primary-solid text-white border-transparent'
                            : 'bg-subtle/60 border-borderline text-ink hover:bg-subtle'
                        }`}
                      >
                        <span className={`block text-[9.5px] font-mono ${active ? 'text-white/80' : 'text-ink-muted'}`}>
                          {el.z}
                        </span>
                        <span className="block font-heading text-[13.5px] font-bold leading-tight">
                          {el.sym}
                        </span>
                      </button>
                    );
                  })}
                </div>

                {selectedEl && (
                  <div className="p-3 rounded-[10px] bg-subtle border border-borderline flex flex-wrap items-center justify-between gap-2 text-[12.5px]">
                    <div>
                      <b className="text-ink">
                        {selectedEl.z}. {selectedEl.name} ({selectedEl.sym})
                      </b>
                      <span className="text-ink-secondary ml-2">• {selectedEl.group}</span>
                    </div>
                    <div className="font-mono text-[12px] text-ink-secondary tabular-nums">
                      M = <b className="text-ink">{selectedEl.mass}</b> • Cấu hình: <b className="text-primary">{selectedEl.cfg}</b>
                    </div>
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <p className="text-[12.5px] font-bold text-ink">Hằng số Vật lý & Hóa học Chuẩn</p>
                <div className="divide-y divide-bordersubtle border border-borderline rounded-[10px] overflow-hidden">
                  {SCIENTIFIC_CONSTANTS.map((c) => (
                    <div
                      key={c.symbol}
                      className="px-3.5 py-2 bg-surface flex items-center justify-between gap-3 text-[12.5px]"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-bold text-primary mr-2">{c.symbol}</span>
                        <span className="text-ink-secondary">{c.name}</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleCopy(c.symbol, c.value)}
                        className="shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-subtle hover:bg-borderline/50 font-mono text-[12px] font-semibold text-ink tabular-nums"
                      >
                        <span>
                          {c.value} {c.unit}
                        </span>
                        {copiedKey === c.symbol ? (
                          <Check size={12.5} className="text-success" />
                        ) : (
                          <Copy size={12.5} className="text-ink-muted" />
                        )}
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
