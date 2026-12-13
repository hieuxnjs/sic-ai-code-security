import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, ShieldAlert, Workflow } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const PAIN_POINTS = [
  {
    icon: ShieldAlert,
    badge: 'Bỏ sót 75%–98%',
    color: 'text-[#FB7185] bg-[#FB7185]/12 border-[#FB7185]/35',
    title: 'Luật tĩnh (Semgrep / Bandit / ESLint)',
    body: 'Chạy nhanh nhưng bỏ sót 75%–98% lỗ hổng thật trên CVEfixes — Recall rất thấp: Python 2.4%, JS/TS 7.8%, Java 17.5%.',
  },
  {
    icon: AlertTriangle,
    badge: 'Bỏ sót 76.4%',
    color: 'text-[#FBBF24] bg-[#FBBF24]/12 border-[#FBBF24]/35',
    title: 'Dán code vào LLM (ChatGPT / Gemini zero-shot)',
    body: 'Chậm, vướng rate-limit, lộ mã nguồn nội bộ; thực nghiệm đối chứng E7 vẫn bỏ sót 76.4% lỗ hổng thật (Recall chỉ 23.6%).',
  },
  {
    icon: Workflow,
    badge: 'Đứt mạch dev',
    color: 'text-[#818CF8] bg-[#818CF8]/12 border-[#818CF8]/35',
    title: 'Quy trình rà soát rời rạc',
    body: 'Lập trình viên phải chuyển qua lại công cụ ngoài, thiếu giải thích ngữ cảnh ngay tại dòng code và thiếu sandbox chạy test an toàn.',
  },
];

const RECALL_BARS = [
  {
    label: 'Semgrep offline (25 luật)',
    val: 9.5,
    valText: '9.5%',
    sub: 'Chính xác cao nhưng độ phủ rất hẹp',
    gradient: 'from-[#FB7185] to-[#E11D48]',
    textCol: 'text-[#FB7185]',
  },
  {
    label: 'LLM Zero-shot (E7 · gemini-3.5-flash)',
    val: 23.6,
    valText: '23.6%',
    sub: 'Bỏ sót 76.4%, chậm & tốn hạn mức Cloud',
    gradient: 'from-[#FBBF24] to-[#D97706]',
    textCol: 'text-[#FBBF24]',
  },
  {
    label: 'Mô hình cục bộ E4 / Hybrid E6',
    val: 85.4,
    valText: '81.5% – 85.4%',
    sub: 'Quét 100% Local · Độ phủ gấp ~9× luật tĩnh',
    gradient: 'from-[#38BDF8] via-[#818CF8] to-[#34D399]',
    textCol: 'text-[#38BDF8]',
  },
];

export const Slide02: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="01 · Bối cảnh"
        slideCode="02"
        title="Vấn đề cần giải quyết"
        subtitle="Luật tĩnh bỏ sót quá nhiều, LLM zero-shot chậm và dễ lộ mã nguồn — cần kết hợp đa tín hiệu ngay trong IDE."
      />

      <div className="grid grid-cols-12 gap-7 flex-1 min-h-0">
        {/* Left: 3 Large Pain Point Cards */}
        <div className="col-span-6 flex flex-col justify-between gap-5">
          {PAIN_POINTS.map((p, idx) => {
            const Icon = p.icon;
            return (
              <motion.div
                key={p.title}
                initial={{ opacity: 0, x: -18 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.08 * idx, type: 'spring', stiffness: 170, damping: 24 }}
                className="glass-card-strong rounded-3xl p-6 flex-1 flex flex-col justify-center gap-3"
              >
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-center gap-3.5">
                    <div className={`w-12 h-12 rounded-xl border flex items-center justify-center shrink-0 ${p.color}`}>
                      <Icon className="w-6 h-6" />
                    </div>
                    <h3 className="font-display text-[26px] font-bold text-[#F8FAFC] leading-tight">
                      {p.title}
                    </h3>
                  </div>
                  <span className={`px-3.5 py-1 rounded-full border font-mono text-[15px] font-bold shrink-0 ${p.color}`}>
                    {p.badge}
                  </span>
                </div>
                <p className="text-[20px] leading-relaxed text-[#CBD5E1] pl-[62px]">
                  {p.body}
                </p>
              </motion.div>
            );
          })}
        </div>

        {/* Right: Animated 2D Recall Comparison Chart */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.14, type: 'spring', stiffness: 170, damping: 26 }}
          className="col-span-6 glass-card-strong rounded-3xl p-8 flex flex-col justify-between border border-[#38BDF8]/30"
        >
          <div>
            <div className="flex items-center justify-between mb-2">
              <span className="font-mono text-[16px] font-bold uppercase tracking-wider text-[#38BDF8]">
                SO SÁNH ĐỘ PHỦ PHÁT HIỆN (RECALL)
              </span>
              <span className="font-mono text-[15px] px-3 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[#CBD5E1]">
                Scale 2D: 0% → 100%
              </span>
            </div>
            <h3 className="font-display text-[30px] font-bold text-[#F8FAFC]">
              Luật tĩnh vs. LLM Zero-shot vs. Local AI
            </h3>
          </div>

          <div className="space-y-8 my-auto">
            {RECALL_BARS.map((bar, idx) => (
              <div key={bar.label} className="space-y-2.5">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="font-display text-[22px] font-bold text-[#F8FAFC]">
                    {bar.label}
                  </span>
                  <span className={`font-mono text-[26px] font-bold tabular-nums shrink-0 ${bar.textCol}`}>
                    {bar.valText}
                  </span>
                </div>

                <div className="h-9 rounded-xl bg-slate-950/90 border border-slate-800 overflow-hidden p-1">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${bar.val}%` }}
                    transition={{ duration: 0.95, delay: 0.22 + idx * 0.16, ease: [0.22, 1, 0.36, 1] }}
                    className={`h-full rounded-lg bg-gradient-to-r ${bar.gradient} shadow-[0_0_20px_rgba(56,189,248,0.28)]`}
                  />
                </div>

                <div className="text-[18px] text-[#94A3B8]">
                  {bar.sub}
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-2xl bg-[#34D399]/12 border border-[#34D399]/35 px-5 py-4 text-[20px] text-[#ECFDF5] leading-snug">
            <strong className="text-[#34D399]">Giải pháp:</strong> Quét 100% Local (Semgrep + UniXcoder) để phủ rộng, chỉ gọi LLM khi dev chủ động yêu cầu.
          </div>
        </motion.div>
      </div>
    </div>
  );
};
