import React from 'react';
import { motion } from 'framer-motion';
import { Box, Shield, Sparkles, Terminal } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';
import { TiltCard } from '../components/TiltCard';

const AI_STEPS = [
  { num: '1', name: 'tree-sitter', sub: 'Tách hàm + SHA-256' },
  { num: '2', name: 'ProbCache', sub: 'Tra theo mã băm' },
  { num: '3', name: 'Semgrep', sub: '25 luật · Đợt 1' },
  { num: '4', name: 'UniXcoder E4', sub: 'CPU · Đợt 2' },
  { num: '5', name: 'Ensemble + XAI', sub: '2 tầng rủi ro' },
];

export const Slide04: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="02 · Kiến trúc"
        slideCode="04"
        title="Kiến trúc tổng thể & Hai luồng xử lý"
        subtitle="Tách biệt tuyệt đối luồng quét 100% local và nhánh LLM / Sandbox theo yêu cầu."
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top Architecture Block */}
        <div className="glass-card-strong rounded-3xl p-6 flex flex-col justify-between gap-5">
          {/* Row 1: VS Code Plugin <-> FastAPI AI Service */}
          <div className="grid grid-cols-12 items-center gap-4">
            <TiltCard className="col-span-3">
              <div className="rounded-2xl bg-[#38BDF8]/12 border border-[#38BDF8]/45 p-5 shadow-[0_0_28px_rgba(56,189,248,0.14)]">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="font-mono text-[15px] font-bold uppercase text-[#38BDF8]">
                    IDE CLIENT
                  </span>
                  <Terminal className="w-6 h-6 text-[#38BDF8]" />
                </div>
                <div className="font-display text-[26px] font-bold text-white leading-tight">
                  VS Code Plugin
                </div>
                <div className="font-mono text-[16px] text-[#CBD5E1] mt-1">
                  TypeScript · Diagnostics · TreeView
                </div>
              </div>
            </TiltCard>

            {/* Animated Bidirectional HTTP/JSON Connector */}
            <div className="col-span-1 flex flex-col items-center justify-center">
              <span className="font-mono text-[15px] font-bold text-[#38BDF8] mb-1">
                HTTP/JSON
              </span>
              <svg viewBox="0 0 100 28" className="w-full h-7 overflow-visible">
                <polygon points="14,7 2,14 14,21" fill="#38BDF8" />
                <line
                  x1="14"
                  y1="14"
                  x2="86"
                  y2="14"
                  stroke="#38BDF8"
                  strokeWidth="3"
                  className="animate-dash-flow"
                />
                <polygon points="86,7 98,14 86,21" fill="#38BDF8" />
                <circle r="4" cy="14" fill="#F8FAFC">
                  <animate
                    attributeName="cx"
                    values="14;86;14"
                    dur="2.2s"
                    repeatCount="indefinite"
                  />
                </circle>
              </svg>
            </div>

            <TiltCard className="col-span-8" maxTilt={3}>
              <div className="rounded-2xl bg-slate-900/85 border border-[#818CF8]/45 p-5">
                <div className="flex items-center justify-between mb-3.5">
                  <div className="flex items-center gap-3">
                    <span className="w-3 h-3 rounded-full bg-[#34D399] animate-pulse" />
                    <span className="font-display text-[26px] font-bold text-white">
                      FastAPI AI Service
                    </span>
                  </div>
                  <span className="font-mono text-[16px] font-semibold px-3 py-1 rounded-lg bg-slate-800 text-[#38BDF8]">
                    Docker · 127.0.0.1:8000
                  </span>
                </div>

                <div className="grid grid-cols-5 gap-3">
                  {AI_STEPS.map((st, idx) => (
                    <motion.div
                      key={st.num}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: 0.08 + idx * 0.06 }}
                      className="rounded-xl bg-slate-950/90 border border-slate-700/70 px-3 py-3 text-center"
                    >
                      <div className="font-mono text-[17px] font-bold text-[#F8FAFC]">
                        {st.num}. {st.name}
                      </div>
                      <div className="text-[15px] text-[#94A3B8] mt-1 leading-tight">
                        {st.sub}
                      </div>
                    </motion.div>
                  ))}
                </div>
              </div>
            </TiltCard>
          </div>

          {/* Row 2: 2 Conditional Branches */}
          <div className="grid grid-cols-12 gap-5">
            <TiltCard className="col-span-6">
              <div className="rounded-2xl bg-[#34D399]/10 border border-[#34D399]/40 px-6 py-4 flex items-center gap-4">
                <div className="w-12 h-12 rounded-xl bg-[#34D399]/15 flex items-center justify-center text-[#34D399] shrink-0">
                  <Box className="w-7 h-7" />
                </div>
                <div>
                  <div className="font-display text-[24px] font-bold text-[#F8FAFC]">
                    Docker Sandbox (Local)
                  </div>
                  <div className="font-mono text-[17px] text-[#34D399] font-semibold">
                    --network none · 256MB RAM · 0.5 CPU
                  </div>
                </div>
              </div>
            </TiltCard>

            <TiltCard className="col-span-6">
              <div className="rounded-2xl bg-[#A855F7]/10 border border-[#A855F7]/40 px-6 py-4 flex items-center gap-4">
                <div className="w-12 h-12 rounded-xl bg-[#A855F7]/15 flex items-center justify-center text-[#C084FC] shrink-0">
                  <Sparkles className="w-7 h-7" />
                </div>
                <div>
                  <div className="font-display text-[24px] font-bold text-[#F8FAFC]">
                    External LLM API (On-Demand)
                  </div>
                  <div className="font-mono text-[17px] text-[#D8B4FE] font-semibold">
                    /explain · /tests · /performance (đã lọc bí mật)
                  </div>
                </div>
              </div>
            </TiltCard>
          </div>
        </div>

        {/* Bottom: 2 Flow Summary Boxes */}
        <div className="grid grid-cols-2 gap-6 flex-1 min-h-0">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.16 }}
            className="glass-card rounded-3xl p-6 border border-[#38BDF8]/40 flex flex-col justify-center gap-2.5"
          >
            <div className="flex items-center gap-3">
              <Shield className="w-7 h-7 text-[#38BDF8]" />
              <h3 className="font-display text-[27px] font-bold text-[#38BDF8]">
                Luồng 1 · Quét tự động (100% Local)
              </h3>
            </div>
            <p className="text-[20px] leading-relaxed text-[#E2E8F0]">
              Chạy <strong>100% Offline</strong>, không phụ thuộc mạng hay LLM. Trả kết quả <strong>2 đợt</strong> (Semgrep trước → UniXcoder E4 sau), hỗ trợ cache SHA-256 và <strong>hủy quét</strong> tức thì.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.22 }}
            className="glass-card rounded-3xl p-6 border border-[#34D399]/40 flex flex-col justify-center gap-2.5"
          >
            <div className="flex items-center gap-3">
              <Sparkles className="w-7 h-7 text-[#34D399]" />
              <h3 className="font-display text-[27px] font-bold text-[#34D399]">
                Luồng 2 · On-Demand LLM &amp; Sandbox
              </h3>
            </div>
            <p className="text-[20px] leading-relaxed text-[#E2E8F0]">
              Chỉ kích hoạt khi dev bấm lệnh cho <strong>đúng 1 hàm</strong> → <strong>lọc bí mật</strong> → LLM phân tích giả định → <strong>dev xác nhận</strong> → sinh &amp; chạy test trong Docker Sandbox.
            </p>
          </motion.div>
        </div>
      </div>
    </div>
  );
};
