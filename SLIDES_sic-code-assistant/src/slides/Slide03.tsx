import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, Container, Crosshair, Layers, Sparkles } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const GOALS = [
  {
    num: '01',
    icon: Crosshair,
    title: 'Quét workspace 2 đợt',
    desc: 'Trả kết quả nhanh đợt 1 (Semgrep), cập nhật đợt 2 (E4), gạch đúng dòng nghi ngờ.',
  },
  {
    num: '02',
    icon: Layers,
    title: 'Phân tầng cảnh báo 2 mức',
    desc: 'HIGH/CRITICAL vs MEDIUM/REVIEW kèm mã CWE, điểm rủi ro & XAI định vị dòng.',
  },
  {
    num: '03',
    icon: Sparkles,
    title: 'Hỗ trợ theo yêu cầu (1 hàm)',
    desc: 'Giải thích lỗi, sinh unit test xác nhận giả định 2 bước và gợi ý tối ưu mã.',
  },
  {
    num: '04',
    icon: Container,
    title: 'Docker Sandbox cô lập',
    desc: 'Chạy unit test do LLM sinh trong container không mạng, an toàn tuyệt đối.',
  },
];

const SUPPORT_ROWS = [
  {
    lang: 'Python',
    scan: 'Đầy đủ (tree-sitter + Semgrep + E4 UniXcoder + XAI)',
    llm: 'Đầy đủ (/explain, /tests, /performance)',
    sandbox: 'Đầy đủ (pytest)',
    sandboxStyle: 'bg-[#34D399]/15 text-[#34D399] border-[#34D399]/40',
    bar: 'bg-[#34D399]',
  },
  {
    lang: 'Java',
    scan: 'Đầy đủ (E4 UniXcoder + Semgrep + XAI)',
    llm: 'Đầy đủ (/explain, /tests, /performance)',
    sandbox: 'Chưa tự động (hướng JUnit)',
    sandboxStyle: 'bg-[#FBBF24]/15 text-[#FBBF24] border-[#FBBF24]/40',
    bar: 'bg-[#38BDF8]',
  },
  {
    lang: 'JS / TS',
    scan: 'Đầy đủ (E4 UniXcoder + Semgrep + XAI)',
    llm: 'Đầy đủ (/explain, /tests, /performance)',
    sandbox: 'Chưa tự động (hướng Jest)',
    sandboxStyle: 'bg-[#FBBF24]/15 text-[#FBBF24] border-[#FBBF24]/40',
    bar: 'bg-[#818CF8]',
  },
];

export const Slide03: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="01 · Phạm vi"
        slideCode="03"
        title="Mục tiêu & Phạm vi hỗ trợ hiện tại"
        subtitle="Bản chốt cuối khóa chạy chung 1 mô hình đa ngôn ngữ E4 + 25 luật Semgrep cho cả 4 ngôn ngữ."
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top Row: 4 Goals */}
        <div className="grid grid-cols-4 gap-5">
          {GOALS.map((g, idx) => {
            const Icon = g.icon;
            return (
              <motion.div
                key={g.num}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.06 * idx, type: 'spring', stiffness: 170, damping: 24 }}
                className="glass-card rounded-2xl p-6 flex flex-col justify-between gap-3"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[28px] font-bold text-[#38BDF8] tabular-nums leading-none">
                    {g.num}
                  </span>
                  <div className="w-11 h-11 rounded-xl bg-[#38BDF8]/12 border border-[#38BDF8]/30 flex items-center justify-center text-[#38BDF8]">
                    <Icon className="w-6 h-6" />
                  </div>
                </div>
                <div>
                  <h3 className="font-display text-[26px] font-bold text-[#F8FAFC] leading-tight mb-2">
                    {g.title}
                  </h3>
                  <p className="text-[20px] leading-snug text-[#CBD5E1]">
                    {g.desc}
                  </p>
                </div>
              </motion.div>
            );
          })}
        </div>

        {/* Bottom Panel: Language Support Table */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, type: 'spring', stiffness: 170, damping: 26 }}
          className="glass-card-strong rounded-3xl p-7 flex-1 flex flex-col justify-between"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="w-6 h-6 text-[#34D399]" />
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                Bảng mức hỗ trợ bản chốt (3 ngôn ngữ)
              </h3>
            </div>
            <span className="font-mono text-[16px] text-[#34D399] px-3.5 py-1 rounded-full bg-[#34D399]/12 border border-[#34D399]/35">
              1 Checkpoint E4 + 25 Luật Semgrep
            </span>
          </div>

          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-700/80 font-mono text-[17px] uppercase text-[#94A3B8]">
                <th className="py-3 pr-4">Ngôn ngữ</th>
                <th className="py-3 pr-4">Quét cục bộ (Local)</th>
                <th className="py-3 pr-4">Hỗ trợ LLM</th>
                <th className="py-3">Docker Sandbox</th>
              </tr>
            </thead>
            <tbody className="text-[20px]">
              {SUPPORT_ROWS.map((row) => (
                <tr
                  key={row.lang}
                  className="border-b border-slate-800/80 last:border-none"
                >
                  <td className="py-4 pr-4">
                    <div className="flex items-center gap-3">
                      <span className={`w-2.5 h-8 rounded-full ${row.bar}`} />
                      <span className="font-display text-[24px] font-bold text-[#F8FAFC]">
                        {row.lang}
                      </span>
                    </div>
                  </td>
                  <td className="py-4 pr-4 text-[#E2E8F0] font-medium">
                    {row.scan}
                  </td>
                  <td className="py-4 pr-4 text-[#CBD5E1]">
                    {row.llm}
                  </td>
                  <td className="py-4">
                    <span
                      className={`inline-flex px-4 py-1.5 rounded-full border font-mono text-[16px] font-bold ${row.sandboxStyle}`}
                    >
                      {row.sandbox}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </motion.div>
      </div>
    </div>
  );
};
