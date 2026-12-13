import React, { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, HelpCircle, MessageSquareQuote } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

interface QAItem {
  id: number;
  tag: string;
  q: string;
  a: string;
}

const QA_ITEMS: QAItem[] = [
  {
    id: 1,
    tag: 'E7 vs Local',
    q: 'Khác gì dán code vào ChatGPT / Gemini?',
    a: 'E7 (gemini-3.5-flash, n=150) bỏ sót 76.4% (Recall 0.236, F1 0.342), chậm 2.4× CPU (610 ms/hàm), rate-limit & lộ code. Hệ thống quét 100% local, LLM chỉ gọi on-demand cho 1 hàm sau lọc bí mật + sandbox.',
  },
  {
    id: 2,
    tag: 'Semgrep vs E4',
    q: 'Vì sao không chỉ dùng Semgrep?',
    a: 'Semgrep bỏ sót 82%–98% lỗ hổng trong CVEfixes (Recall chỉ 2.4%–17.5%); E4 UniXcoder nâng Recall lên 85.4%.',
  },
  {
    id: 3,
    tag: 'E4 vs E5',
    q: 'Vì sao chọn UniXcoder thay vì CodeBERT?',
    a: 'Trên 26.650 mẫu (E4 vs E5), UniXcoder cao hơn về ROC-AUC (0.6615 vs 0.6496) & PR-AUC (0.5192 vs 0.5113) trên cả 4 ngôn ngữ, và giảm gần nửa tỉ lệ cắt cụt >512 token (14.06% vs 25.70%).',
  },
  {
    id: 4,
    tag: 'FP32 vs INT8',
    q: 'Tại sao không dùng INT8 cho CPU?',
    a: 'Benchmark 200 hàm: INT8 nhanh 1.29× nhưng tụt ROC-AUC -0.0666 và PR-AUC -0.1107, phá vỡ ngưỡng 0.05. Giữ FP32 (~257 ms/hàm, 480 MB).',
  },
  {
    id: 5,
    tag: 'Ensemble E6',
    q: 'Ensemble có cải thiện F1 không?',
    a: 'F1 tương đương (0.562 vs 0.567), nhưng E6b_and đạt Precision 89.1% (giảm 70.7% FP; Java 100%), E6c_fusion tăng PR-AUC +0.0199 và cắt 102 FP.',
  },
  {
    id: 6,
    tag: 'Giới hạn AI',
    q: 'Vì sao không tin hoàn toàn mô hình?',
    a: 'Chỉ đọc 1 hàm (512 token), nhãn CVEfixes nhiễu, top-20 WebGoat có 18/20 FP → cần phân tầng, Top-N và human-in-the-loop.',
  },
  {
    id: 7,
    tag: 'Quyền riêng tư',
    q: 'Code của dev có bị gửi ra ngoài không?',
    a: 'Không khi quét (100% local). Chỉ gửi đúng 1 hàm tới LLM khi dev bấm lệnh sau khi lọc qua secrets_filter.py.',
  },
  {
    id: 8,
    tag: 'Anti-Leakage',
    q: 'Ngưỡng chọn thế nào? Có rò rỉ tập test?',
    a: 'Khử trùng SHA-256 trước khi chia theo project; mọi ngưỡng chọn duy nhất trên val (min_recall = 0.75); tập test chấm 1 lần sau khi chốt.',
  },
  {
    id: 9,
    tag: 'Sandbox',
    q: 'Vì sao cần Docker Sandbox?',
    a: 'Code test LLM sinh không tin cậy; chạy cô lập trong container --network none, 256 MB RAM, 0.5 CPU, timeout 10s.',
  },
];

export const Slide17: React.FC = () => {
  const [openIds, setOpenIds] = useState<number[]>([1]);

  const toggleCard = (id: number) => {
    setOpenIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const allOpen = openIds.length === QA_ITEMS.length;
  const toggleAll = () => {
    setOpenIds(allOpen ? [] : QA_ITEMS.map((item) => item.id));
  };

  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="07 · Hỏi đáp"
        slideCode="17"
        title="Q&A — Cảm ơn Hội đồng & Ban Giám khảo"
        subtitle="Click vào từng thẻ phản biện để mở nhanh câu trả lời ngắn gọn kèm số liệu thực nghiệm E1–E7."
        accent="indigo"
      />

      {/* Control Bar */}
      <div className="flex items-center justify-between -mt-2 mb-3.5">
        <div className="flex items-center gap-2.5 font-mono text-[16px] text-[#CBD5E1]">
          <MessageSquareQuote className="w-5 h-5 text-[#38BDF8]" />
          <span>
            Đang mở <strong className="text-[#38BDF8] tabular-nums">{openIds.length}</strong> / 9 câu hỏi phản biện
          </span>
        </div>

        <button
          type="button"
          onClick={toggleAll}
          className="px-4 py-1.5 rounded-xl font-mono text-[16px] font-bold bg-[#818CF8]/18 text-[#E0E7FF] border border-[#818CF8]/45 hover:bg-[#818CF8]/30 transition"
        >
          {allOpen ? 'Thu gọn tất cả' : 'Mở tất cả 9 câu trả lời'}
        </button>
      </div>

      {/* 3x3 Interactive Cards Grid */}
      <div className="grid grid-cols-3 grid-rows-3 gap-4 flex-1 min-h-0">
        {QA_ITEMS.map((item, idx) => {
          const isOpen = openIds.includes(item.id);
          return (
            <motion.button
              key={item.id}
              type="button"
              onClick={() => toggleCard(item.id)}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.035 * idx }}
              className={`text-left rounded-2xl p-4 flex flex-col justify-between transition border overflow-hidden ${
                isOpen
                  ? 'glass-card-strong border-[#38BDF8]/60 shadow-[0_0_24px_rgba(56,189,248,0.16)]'
                  : 'glass-card border-slate-700/60 hover:border-[#818CF8]/55'
              }`}
            >
              <div className="flex items-center justify-between gap-2 w-full">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[15px] font-bold px-2.5 py-0.5 rounded bg-[#38BDF8]/18 text-[#38BDF8] tabular-nums">
                    Q{item.id}
                  </span>
                  <span className="font-mono text-[14.5px] uppercase tracking-wider text-[#A5B4FC] font-semibold">
                    {item.tag}
                  </span>
                </div>
                <ChevronDown
                  className={`w-5 h-5 text-[#94A3B8] shrink-0 transition-transform duration-200 ${
                    isOpen ? 'rotate-180 text-[#38BDF8]' : ''
                  }`}
                />
              </div>

              <div className="font-display text-[20px] font-bold text-[#F8FAFC] leading-snug my-1">
                {item.q}
              </div>

              <div className="flex-1 flex items-end w-full min-h-0">
                <AnimatePresence mode="wait">
                  {isOpen ? (
                    <motion.p
                      key="answer"
                      initial={{ opacity: 0, y: 5 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -4 }}
                      transition={{ duration: 0.16 }}
                      className="text-[16.5px] leading-snug text-[#E2E8F0] pt-2 border-t border-slate-700/75 w-full"
                    >
                      {item.a}
                    </motion.p>
                  ) : (
                    <motion.div
                      key="hint"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      className="flex items-center gap-2 font-mono text-[15px] text-[#94A3B8] pt-1"
                    >
                      <HelpCircle className="w-4 h-4 text-[#818CF8]" />
                      <span>Click để mở câu trả lời</span>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
};
