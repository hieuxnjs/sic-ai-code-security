import React from 'react';
import { motion } from 'framer-motion';
import { Cpu, Filter, Layers, Scale, Sliders } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const CORE_CONFIG = [
  {
    icon: Cpu,
    label: 'Backbone (ml/train.py)',
    value: 'microsoft/unixcoder-base',
    detail: '~125M tham số, suy luận ổn định trên CPU',
    color: 'text-[#38BDF8]',
  },
  {
    icon: Filter,
    label: 'Đầu vào & Hàm dài',
    value: 'Max 512 tok · head_tail',
    detail: '256 token đầu + 256 token cuối hàm',
    color: 'text-[#818CF8]',
  },
  {
    icon: Scale,
    label: 'Huấn luyện',
    value: 'class_weights · EarlyStop',
    detail: 'Trọng số lớp từ train, dừng sớm theo F1 val',
    color: 'text-[#C084FC]',
  },
  {
    icon: Sliders,
    label: 'Chọn ngưỡng',
    value: 'Val ưu tiên Recall ≥ 0.75',
    detail: 'Chốt ngưỡng trên val, chấm test đúng 1 lần',
    color: 'text-[#34D399]',
  },
];

const EXPERIMENTS = [
  {
    code: 'E1',
    name: 'Luật tĩnh',
    desc: 'Semgrep / Bandit / ESLint',
    style: 'border-slate-700 bg-slate-900/75 text-slate-200',
    badge: 'bg-slate-800 text-slate-200',
  },
  {
    code: 'E2',
    name: 'TF-IDF + RF',
    desc: 'Baseline ML cổ điển',
    style: 'border-[#FBBF24]/35 bg-[#FBBF24]/8 text-[#FBBF24]',
    badge: 'bg-[#FBBF24]/20 text-[#FBBF24]',
  },
  {
    code: 'E3',
    name: 'UniXcoder riêng',
    desc: 'Py, Java · 3 seed (42, 43, 44)',
    style: 'border-[#38BDF8]/45 bg-[#38BDF8]/10 text-[#38BDF8]',
    badge: 'bg-[#38BDF8]/20 text-[#38BDF8]',
  },
  {
    code: 'E4',
    name: 'UniXcoder chung',
    desc: '4 ngôn ngữ · 26.650 mẫu',
    style: 'border-[#818CF8]/50 bg-[#818CF8]/12 text-[#A5B4FC]',
    badge: 'bg-[#818CF8]/25 text-[#C7D2FE]',
  },
  {
    code: 'E5',
    name: 'CodeBERT đối chứng',
    desc: 'So sánh trực tiếp E4 (n=3.629)',
    style: 'border-[#A855F7]/40 bg-[#A855F7]/10 text-[#D8B4FE]',
    badge: 'bg-[#A855F7]/20 text-[#D8B4FE]',
  },
  {
    code: 'E6',
    name: 'Hybrid Ensemble',
    desc: 'OR / AND / Fusion 2 tầng',
    style: 'border-[#34D399]/50 bg-[#34D399]/12 text-[#34D399]',
    badge: 'bg-[#34D399]/20 text-[#34D399]',
  },
  {
    code: 'E7',
    name: 'LLM Zero-shot',
    desc: 'gemini-3.5-flash (150 mẫu)',
    style: 'border-[#FB7185]/45 bg-[#FB7185]/10 text-[#FB7185]',
    badge: 'bg-[#FB7185]/20 text-[#FB7185]',
  },
];

export const Slide06: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="03 · Mô hình"
        slideCode="06"
        title="Pipeline mô hình & Lộ trình thực nghiệm (E1–E7)"
        subtitle="Thiết kế chuỗi 7 thí nghiệm đối chứng sòng phẳng từ luật tĩnh, ML cổ điển, CodeBERT đến LLM Zero-shot."
        accent="indigo"
      />

      <div className="flex-1 flex flex-col justify-between gap-6 min-h-0">
        {/* Top: 4 Core Configuration Cards */}
        <div className="grid grid-cols-4 gap-5">
          {CORE_CONFIG.map((cfg, idx) => {
            const Icon = cfg.icon;
            return (
              <motion.div
                key={cfg.label}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.06 * idx }}
                className="glass-card-strong rounded-2xl p-6 flex flex-col justify-between gap-2.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[15px] uppercase tracking-wider text-[#94A3B8]">
                    {cfg.label}
                  </span>
                  <Icon className={`w-6 h-6 ${cfg.color}`} />
                </div>
                <div className={`font-mono text-[20px] font-bold leading-snug ${cfg.color}`}>
                  {cfg.value}
                </div>
                <p className="text-[19px] text-[#CBD5E1] leading-snug">
                  {cfg.detail}
                </p>
              </motion.div>
            );
          })}
        </div>

        {/* Bottom: 7 Connected Experiment Cards (4 top + 3 bottom centered) */}
        <div className="glass-card-strong rounded-3xl p-7 flex-1 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <Layers className="w-6 h-6 text-[#38BDF8]" />
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                Lộ trình 7 nhóm thí nghiệm đối chứng (E1 → E7)
              </h3>
            </div>
            <span className="font-mono text-[16px] text-[#34D399]">
              Cùng quy chuẩn split · Cùng bộ chỉ số
            </span>
          </div>

          <div className="grid grid-cols-4 gap-4 mb-4">
            {EXPERIMENTS.slice(0, 4).map((exp, idx) => (
              <motion.div
                key={exp.code}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.14 + idx * 0.05 }}
                className={`rounded-2xl border p-5 flex flex-col justify-between gap-2 ${exp.style}`}
              >
                <div className="flex items-center justify-between">
                  <span className={`font-mono text-[18px] font-bold px-3 py-0.5 rounded-lg ${exp.badge}`}>
                    {exp.code}
                  </span>
                </div>
                <div className="font-display text-[24px] font-bold text-[#F8FAFC] leading-tight">
                  {exp.name}
                </div>
                <p className="text-[19px] text-[#CBD5E1] leading-snug">
                  {exp.desc}
                </p>
              </motion.div>
            ))}
          </div>

          <div className="grid grid-cols-3 gap-5">
            {EXPERIMENTS.slice(4).map((exp, idx) => (
              <motion.div
                key={exp.code}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.34 + idx * 0.06 }}
                className={`rounded-2xl border p-5 flex flex-col justify-between gap-2 ${exp.style}`}
              >
                <div className="flex items-center justify-between">
                  <span className={`font-mono text-[18px] font-bold px-3 py-0.5 rounded-lg ${exp.badge}`}>
                    {exp.code}
                  </span>
                </div>
                <div className="font-display text-[24px] font-bold text-[#F8FAFC] leading-tight">
                  {exp.name}
                </div>
                <p className="text-[19px] text-[#CBD5E1] leading-snug">
                  {exp.desc}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
