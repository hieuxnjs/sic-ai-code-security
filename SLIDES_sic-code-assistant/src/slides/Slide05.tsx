import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, Database, ShieldCheck } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const DATASETS = [
  {
    lang: 'Python',
    count: '7.174',
    pct: (7174 / 26650) * 100,
    vulnRate: '36.1% lỗi',
    detail: 'Làm sạch chuẩn hóa & khử trùng lặp SHA-256',
    color: 'from-[#34D399] to-[#10B981]',
    textCol: 'text-[#34D399]',
  },
  {
    lang: 'Java',
    count: '7.719',
    pct: (7719 / 26650) * 100,
    vulnRate: '36.5% lỗi',
    detail: 'Loại 332 mâu thuẫn + 214 trùng · 277 project',
    color: 'from-[#38BDF8] to-[#0EA5E9]',
    textCol: 'text-[#38BDF8]',
  },
  {
    lang: 'JS / TS',
    count: '11.757',
    pct: (11757 / 26650) * 100,
    vulnRate: '35.6% lỗi',
    detail: 'Loại 80.095 mẫu minified (85% dữ liệu thô) + 1.010 mâu thuẫn',
    color: 'from-[#818CF8] to-[#A855F7]',
    textCol: 'text-[#C084FC]',
  },
];

const RULES = [
  {
    num: '01',
    title: 'SEED = 42 & Khử trùng SHA-256 trước khi chia',
    desc: 'Chuẩn hóa mã và khử trùng hoàn toàn (0 hash trùng giữa train / val / test).',
  },
  {
    num: '02',
    title: 'Chia split theo project — cấm chia random',
    desc: 'Toàn bộ cặp hàm before / after của cùng dự án luôn nằm trong cùng một tập.',
  },
  {
    num: '03',
    title: 'Val / Test giữ nguyên phân bố thực tế',
    desc: 'Không oversample hay cân bằng giả tạo trên tập đánh giá; vectorizer chỉ fit trên train.',
  },
  {
    num: '04',
    title: 'Ngưỡng chọn trên val · Test chấm đúng 1 lần',
    desc: 'Áp dụng xuyên suốt E1–E7: mọi threshold & cấu hình chốt trên val trước khi đánh giá test.',
  },
];

export const Slide05: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="03 · Dữ liệu"
        slideCode="05"
        title="Dữ liệu (26.650 hàm) & Kỷ luật chống rò rỉ"
        subtitle="Nguồn CVEfixes v1.0.8 (.parquet) — làm sạch triệt để nhiễu minified và tuân thủ 4 kỷ luật chống Data Leakage."
        accent="indigo"
      />

      <div className="grid grid-cols-12 gap-7 flex-1 min-h-0">
        {/* Left: Dataset Scale & Splits */}
        <motion.div
          initial={{ opacity: 0, x: -18 }}
          animate={{ opacity: 1, x: 0 }}
          className="col-span-6 glass-card-strong rounded-3xl p-7 border border-[#818CF8]/35 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-1">
              <span className="font-mono text-[16px] font-bold uppercase tracking-wider text-[#818CF8] flex items-center gap-2">
                <Database className="w-5 h-5" />
                TỔNG QUY MÔ SẠCH · CVEFIXES v1.0.8
              </span>
              <span className="font-mono text-[16px] font-bold px-3 py-1 rounded-lg bg-[#FB7185]/15 text-[#FB7185] border border-[#FB7185]/35">
                36.02% lỗi
              </span>
            </div>

            <div className="flex items-baseline gap-4 mt-2">
              <span className="font-mono text-[72px] font-bold tabular-nums leading-none text-gradient-indigo">
                26.650
              </span>
              <span className="text-[22px] text-[#CBD5E1]">hàm sạch</span>
            </div>

            <div className="grid grid-cols-3 gap-3 mt-4 font-mono text-[18px] tabular-nums">
              <div className="rounded-xl bg-slate-900/90 border border-slate-800 px-3.5 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">TRAIN</div>
                <div className="font-bold text-[#38BDF8]">19.382</div>
              </div>
              <div className="rounded-xl bg-slate-900/90 border border-slate-800 px-3.5 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">VAL</div>
                <div className="font-bold text-[#818CF8]">3.639</div>
              </div>
              <div className="rounded-xl bg-slate-900/90 border border-slate-800 px-3.5 py-2.5 text-center">
                <div className="text-[15px] text-[#94A3B8]">TEST</div>
                <div className="font-bold text-[#34D399]">3.629</div>
              </div>
            </div>
          </div>

          {/* Animated 2D Bars */}
          <div className="space-y-5 mt-5">
            {DATASETS.map((d, i) => (
              <div key={d.lang} className="space-y-1.5">
                <div className="flex items-baseline justify-between">
                  <div className="flex items-baseline gap-2.5">
                    <span className="font-display text-[24px] font-bold text-[#F8FAFC]">
                      {d.lang}
                    </span>
                    <span className="font-mono text-[16px] text-[#94A3B8]">
                      ({d.vulnRate})
                    </span>
                  </div>
                  <span className={`font-mono text-[24px] font-bold tabular-nums ${d.textCol}`}>
                    {d.count}
                  </span>
                </div>
                <div className="h-4 rounded-full bg-slate-950 border border-slate-800 overflow-hidden p-0.5">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${d.pct}%` }}
                    transition={{ duration: 0.9, delay: 0.18 + i * 0.12 }}
                    className={`h-full rounded-full bg-gradient-to-r ${d.color}`}
                  />
                </div>
                <div className="text-[18px] text-[#CBD5E1]">
                  {d.detail}
                </div>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Right: 4 Anti-Leakage Disciplines */}
        <motion.div
          initial={{ opacity: 0, x: 18 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.08 }}
          className="col-span-6 glass-card-strong rounded-3xl p-7 border border-[#34D399]/35 flex flex-col justify-between"
        >
          <div className="flex items-center gap-3.5 mb-3">
            <div className="w-12 h-12 rounded-xl bg-[#34D399]/15 border border-[#34D399]/40 flex items-center justify-center text-[#34D399]">
              <ShieldCheck className="w-7 h-7" />
            </div>
            <div>
              <div className="font-mono text-[15px] font-bold uppercase tracking-wider text-[#34D399]">
                ANTI-LEAKAGE PROTOCOL (E1 – E7)
              </div>
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                4 kỷ luật chống rò rỉ dữ liệu
              </h3>
            </div>
          </div>

          <div className="space-y-4 flex-1 flex flex-col justify-center">
            {RULES.map((rule, idx) => (
              <motion.div
                key={rule.num}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.12 + idx * 0.07 }}
                className="rounded-2xl bg-slate-900/80 border border-slate-800 p-5 flex items-start gap-4"
              >
                <span className="font-mono text-[18px] font-bold px-3 py-1 rounded-lg bg-[#34D399]/15 text-[#34D399] tabular-nums shrink-0">
                  {rule.num}
                </span>
                <div>
                  <div className="font-display text-[22px] font-bold text-[#F8FAFC] flex items-center gap-2 leading-snug">
                    <span>{rule.title}</span>
                    <CheckCircle2 className="w-5 h-5 text-[#34D399] shrink-0" />
                  </div>
                  <p className="text-[19px] leading-snug text-[#CBD5E1] mt-1">
                    {rule.desc}
                  </p>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  );
};
