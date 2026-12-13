import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  CheckCircle2,
  ChevronRight,
  FileCode2,
  FolderTree,
  Play,
  ShieldAlert,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

type QuickFixKey = 'explain' | 'test' | 'optimize';

const QUICK_FIXES: Record<
  QuickFixKey,
  { label: string; endpoint: string; detail: string; style: string }
> = {
  explain: {
    label: 'Giải thích lỗi',
    endpoint: 'POST /explain',
    detail: 'CWE-89 SQL Injection: nối chuỗi trực tiếp username vào query. Khuyến nghị dùng parameterized query (?).',
    style: 'text-[#38BDF8] border-[#38BDF8]/50 bg-[#38BDF8]/15',
  },
  test: {
    label: 'Sinh unit test',
    endpoint: 'POST /tests (2 bước)',
    detail: 'Bước 1: Trả JSON giả định đầu vào để dev duyệt → Bước 2: Sinh pytest & chạy cô lập trong Docker Sandbox.',
    style: 'text-[#34D399] border-[#34D399]/50 bg-[#34D399]/15',
  },
  optimize: {
    label: 'Gợi ý tối ưu',
    endpoint: 'POST /performance',
    detail: 'Refactor sang context manager (with conn.cursor()) và tái sử dụng truy vấn có tham số hóa.',
    style: 'text-[#C084FC] border-[#A855F7]/50 bg-[#A855F7]/15',
  },
};

const FEATURES = [
  'Quét theo lô toàn workspace (tự bỏ node_modules, .git, venv, target).',
  'Tiến trình theo pha (parsing → semgrep → model → xai), nút Hủy & cache code_hash.',
  'Diagnostics gạch sóng đúng dòng kèm CWE, điểm rủi ro & XAI.',
  'Sinh test 2 bước: duyệt giả định JSON → chạy kiểm chứng Docker Sandbox.',
  'Đóng gói .vsix hoàn chỉnh & hỗ trợ xuất báo cáo quét.',
];

const DEMO_STEPS = [
  'Mở samples/, bấm Scan',
  'Semgrep đợt 1, E4 đợt 2',
  'Tree View mở mục HIGH',
  'Gọi /explain tại dòng lỗi',
  '/tests duyệt JSON & Sandbox',
  'Chốt số liệu E1 – E7',
];

export const Slide13: React.FC = () => {
  const [activeFix, setActiveFix] = useState<QuickFixKey>('explain');
  const currentFix = QUICK_FIXES[activeFix];

  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="05 · Sản phẩm"
        slideCode="13"
        title="Trải nghiệm Plugin VS Code & Kịch bản Demo"
        subtitle="Biến pipeline AI phía sau thành Diagnostics, Tree View phân tầng và Quick Fix xác nhận 2 bước ngay trong IDE."
        accent="cyan"
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* Top: VS Code Mockup (7 cols) + Features (5 cols) */}
        <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
          {/* Interactive VS Code Mockup */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            className="col-span-7 rounded-3xl bg-[#070B16]/95 border border-slate-700/80 shadow-2xl overflow-hidden flex flex-col"
          >
            {/* Title Bar */}
            <div className="px-5 py-3 bg-slate-900/95 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <span className="w-3.5 h-3.5 rounded-full bg-[#FB7185]/80" />
                <span className="w-3.5 h-3.5 rounded-full bg-[#FBBF24]/80" />
                <span className="w-3.5 h-3.5 rounded-full bg-[#34D399]/80" />
                <span className="ml-2 font-mono text-[16px] text-[#E2E8F0]">
                  SIC Code Assistant — samples/sqli.py
                </span>
              </div>
              <span className="font-mono text-[15px] px-3 py-0.5 rounded bg-[#34D399]/15 text-[#34D399] font-bold">
                ● .vsix Ready
              </span>
            </div>

            {/* Body */}
            <div className="grid grid-cols-12 flex-1 min-h-0">
              {/* Sidebar Tree View */}
              <div className="col-span-4 bg-[#090F1E] border-r border-slate-800 p-4 flex flex-col gap-3">
                <div className="flex items-center gap-2 font-mono text-[15px] font-bold uppercase text-[#94A3B8]">
                  <FolderTree className="w-4 h-4 text-[#38BDF8]" />
                  <span>TREE VIEW</span>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between font-mono text-[15px] font-bold text-[#34D399]">
                    <span>▼ HIGH / CRIT</span>
                    <span className="px-2 rounded bg-[#34D399]/15">2</span>
                  </div>
                  <div className="rounded-xl bg-[#38BDF8]/16 border border-[#38BDF8]/50 px-3 py-2.5 space-y-0.5">
                    <div className="font-mono text-[16px] font-bold text-white flex items-center gap-1.5">
                      <ShieldAlert className="w-4 h-4 text-[#FB7185] shrink-0" />
                      <span>sqli.py : L3</span>
                    </div>
                    <div className="font-mono text-[14.5px] text-[#34D399]">
                      CWE-89 · model+semgrep
                    </div>
                  </div>
                </div>

                <div className="space-y-2 pt-1">
                  <div className="flex items-center justify-between font-mono text-[15px] font-bold text-[#FBBF24]">
                    <span>▼ MEDIUM</span>
                    <span className="px-2 rounded bg-[#FBBF24]/15">1</span>
                  </div>
                  <div className="rounded-xl bg-slate-900/80 border border-slate-800 px-3 py-2">
                    <div className="font-mono text-[15.5px] text-[#CBD5E1]">
                      TaskHolder.java : 63
                    </div>
                    <div className="font-mono text-[14px] text-[#FBBF24]">
                      CWE-502 · E4 model
                    </div>
                  </div>
                </div>
              </div>

              {/* Editor + Interactive Quick Fix */}
              <div className="col-span-8 p-4 flex flex-col justify-between bg-[#050812]">
                <div>
                  <div className="flex items-center justify-between font-mono text-[15px] pb-2 mb-2.5 border-b border-slate-800">
                    <span className="flex items-center gap-2 text-[#F8FAFC] font-semibold">
                      <FileCode2 className="w-4 h-4 text-[#38BDF8]" />
                      sqli.py
                    </span>
                    <span className="text-[#FB7185] font-bold">XAI Δp +0.1538</span>
                  </div>

                  <div className="font-mono text-[16.5px] leading-[1.65] space-y-1 text-[#CBD5E1]">
                    <div>
                      <span className="text-slate-600 mr-3">1</span>
                      <span className="text-[#818CF8]">def</span> get_user(conn, username):
                    </div>
                    <div className="bg-[#FB7185]/16 -mx-4 px-4 py-1 border-l-4 border-[#FB7185]">
                      <span className="text-[#FB7185] font-bold mr-3">3</span>
                      <span className="text-[#FB7185] underline decoration-wavy font-bold">
                        query = &quot;SELECT * ... &quot; + username
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-600 mr-3">4</span>
                      <span className="pl-2">cursor.execute(query)</span>
                    </div>
                  </div>
                </div>

                {/* Quick Fix Interactive Popup */}
                <div className="mt-3 rounded-2xl bg-slate-900/95 border border-[#38BDF8]/45 p-3.5 space-y-2.5">
                  <div className="flex items-center justify-between font-mono text-[15px]">
                    <span className="flex items-center gap-1.5 font-bold text-[#38BDF8] uppercase">
                      <Sparkles className="w-4 h-4" />
                      Quick Fix (Bấm thử)
                    </span>
                    <span className="text-[#94A3B8]">{currentFix.endpoint}</span>
                  </div>

                  <div className="grid grid-cols-3 gap-2">
                    {(['explain', 'test', 'optimize'] as QuickFixKey[]).map((key) => {
                      const item = QUICK_FIXES[key];
                      const active = activeFix === key;
                      return (
                        <button
                          key={key}
                          type="button"
                          onClick={() => setActiveFix(key)}
                          className={`px-2.5 py-2 rounded-lg font-mono text-[15px] font-bold transition border text-center ${
                            active
                              ? item.style
                              : 'bg-slate-950 text-[#94A3B8] border-slate-800 hover:text-white'
                          }`}
                        >
                          {item.label}
                        </button>
                      );
                    })}
                  </div>

                  <div className="rounded-xl bg-slate-950 border border-slate-800 px-3.5 py-2.5 text-[18px] text-[#E2E8F0] leading-snug">
                    {currentFix.detail}
                  </div>
                </div>
              </div>
            </div>
          </motion.div>

          {/* Right: Implemented Features */}
          <motion.div
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.08 }}
            className="col-span-5 glass-card-strong rounded-3xl p-6 flex flex-col justify-between"
          >
            <div className="flex items-center gap-3 mb-2">
              <div className="w-11 h-11 rounded-xl bg-[#38BDF8]/15 border border-[#38BDF8]/35 flex items-center justify-center text-[#38BDF8]">
                <Wrench className="w-6 h-6" />
              </div>
              <h3 className="font-display text-[26px] font-bold text-[#F8FAFC]">
                Tính năng hoàn thiện (.vsix)
              </h3>
            </div>

            <div className="space-y-3 flex-1 flex flex-col justify-center">
              {FEATURES.map((f, idx) => (
                <motion.div
                  key={f}
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.12 + idx * 0.05 }}
                  className="flex items-start gap-3 rounded-xl bg-slate-900/80 border border-slate-800 px-4 py-3"
                >
                  <CheckCircle2 className="w-5 h-5 text-[#34D399] shrink-0 mt-1" />
                  <span className="text-[19.5px] leading-snug text-[#E2E8F0]">{f}</span>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>

        {/* Bottom: 6-Step Demo Strip (5-7 minutes) */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="glass-card-strong rounded-2xl px-6 py-4 border border-[#38BDF8]/30"
        >
          <div className="flex items-center justify-between mb-3">
            <span className="flex items-center gap-2 font-mono text-[16px] font-bold uppercase tracking-wider text-[#38BDF8]">
              <Play className="w-5 h-5 fill-current" />
              KỊCH BẢN DEMO TRỰC TIẾP (5–7 PHÚT)
            </span>
          </div>

          <div className="grid grid-cols-6 gap-3">
            {DEMO_STEPS.map((step, idx) => (
              <div
                key={step}
                className="relative flex items-center gap-2.5 rounded-xl bg-slate-900/90 border border-slate-800 px-3.5 py-2.5"
              >
                <span className="w-7 h-7 rounded-lg bg-[#38BDF8]/15 border border-[#38BDF8]/40 text-[#38BDF8] font-mono text-[16px] font-bold flex items-center justify-center shrink-0 tabular-nums">
                  {idx + 1}
                </span>
                <span className="text-[17px] text-[#F8FAFC] leading-tight font-semibold">
                  {step}
                </span>
                {idx < DEMO_STEPS.length - 1 && (
                  <ChevronRight className="w-4 h-4 text-slate-500 absolute -right-3 z-10" />
                )}
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  );
};
