import React from 'react';
import { motion } from 'framer-motion';
import { Award, CheckCircle2, Compass, Quote, Rocket } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const CONCLUSIONS = [
  'Hoàn thiện SIC Code Assistant (Plugin VS Code + FastAPI AI Service + Docker Sandbox) cho Python, Java và JS/TS.',
  'Hoàn tất chuỗi thực nghiệm E1 → E7 chuẩn chống data leakage trên 26.650 hàm sạch, chốt triển khai 1 mô hình chung E4 UniXcoder.',
  'Triển khai Hybrid Ensemble 2 tầng (Precision 89.1% đa ngôn ngữ, 100% Java, 88.9% Python) và kiểm chứng thực tế trên OWASP WebGoat.',
];

const ROADMAP = [
  {
    num: '01',
    title: 'Hiệu chuẩn xác suất (Temperature Scaling)',
    desc: 'Khắc phục bão hòa Softmax, ổn định ngưỡng và tăng độ sắc nét của XAI.',
  },
  {
    num: '02',
    title: 'Tối ưu CPU: ONNX Runtime FP32 / QAT',
    desc: 'Giảm độ trễ ~257 ms/hàm mà vẫn bảo toàn PR-AUC thay cho Dynamic INT8.',
  },
  {
    num: '03',
    title: 'Ngữ cảnh liên hàm (Call Graph)',
    desc: 'Kết hợp Call Graph từ tree-sitter hoặc Semgrep Pro để theo dõi taint liên file.',
  },
  {
    num: '04',
    title: 'Sandbox JUnit / Jest & Phản hồi Đúng / FP',
    desc: 'Mở rộng chạy test tự động cho Java, JS/TS và thu thập nhãn phản hồi từ IDE.',
  },
];

export const Slide16: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="06 · Tổng kết"
        slideCode="16"
        title="Kết luận & Hướng phát triển"
        subtitle="Tổng kết 3 thành tựu cốt lõi đã kiểm chứng và 4 hướng nâng cấp kỹ thuật tiếp theo."
        accent="cyan"
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
          {/* Left: 3 Core Conclusions */}
          <motion.div
            initial={{ opacity: 0, x: -16 }}
            animate={{ opacity: 1, x: 0 }}
            className="col-span-6 glass-card-strong rounded-3xl p-7 border border-[#38BDF8]/35 flex flex-col justify-between"
          >
            <div className="flex items-center gap-3 mb-2">
              <div className="w-11 h-11 rounded-xl bg-[#34D399]/15 border border-[#34D399]/40 flex items-center justify-center text-[#34D399]">
                <Award className="w-6 h-6" />
              </div>
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                3 Kết luận cốt lõi
              </h3>
            </div>

            <div className="space-y-4 flex-1 flex flex-col justify-center">
              {CONCLUSIONS.map((c, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.08 + idx * 0.07 }}
                  className="flex items-start gap-3.5 rounded-2xl bg-slate-900/80 border border-slate-800 p-5"
                >
                  <CheckCircle2 className="w-6 h-6 text-[#34D399] shrink-0 mt-1" />
                  <span className="text-[20.5px] leading-relaxed text-[#F8FAFC]">
                    {c}
                  </span>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Right: 4 Roadmap Items */}
          <motion.div
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.08 }}
            className="col-span-6 glass-card-strong rounded-3xl p-7 border border-[#818CF8]/35 flex flex-col justify-between"
          >
            <div className="flex items-center gap-3 mb-2">
              <div className="w-11 h-11 rounded-xl bg-[#818CF8]/15 border border-[#818CF8]/40 flex items-center justify-center text-[#818CF8]">
                <Rocket className="w-6 h-6" />
              </div>
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                4 Hướng phát triển
              </h3>
            </div>

            <div className="space-y-3.5 flex-1 flex flex-col justify-center">
              {ROADMAP.map((r, idx) => (
                <motion.div
                  key={r.num}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.12 + idx * 0.06 }}
                  className="flex items-start gap-4 rounded-2xl bg-slate-900/80 border border-slate-800 px-5 py-3.5"
                >
                  <span className="font-mono text-[17px] font-bold px-2.5 py-1 rounded-lg bg-[#818CF8]/20 text-[#C7D2FE] tabular-nums shrink-0 mt-0.5">
                    {r.num}
                  </span>
                  <div>
                    <div className="font-display text-[21px] font-bold text-[#F8FAFC] leading-snug">
                      {r.title}
                    </div>
                    <div className="text-[19px] text-[#CBD5E1] leading-snug mt-0.5">
                      {r.desc}
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>

        {/* Bottom Highlight Quote Box */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.24 }}
          className="rounded-3xl bg-gradient-to-r from-[#38BDF8]/16 via-[#818CF8]/16 to-[#A855F7]/16 border border-[#38BDF8]/45 px-8 py-5 flex items-center gap-5 shadow-[0_0_40px_rgba(56,189,248,0.14)]"
        >
          <div className="w-13 h-13 p-3 rounded-2xl bg-[#38BDF8]/20 border border-[#38BDF8]/45 flex items-center justify-center text-[#38BDF8] shrink-0">
            <Quote className="w-7 h-7" />
          </div>
          <p className="font-display text-[24px] font-semibold italic leading-snug text-[#F8FAFC] flex-1">
            “SIC Code Assistant chứng minh một hướng đi thực tế cho AI trong bảo mật mã nguồn: quét cục bộ bảo vệ quyền riêng tư, kết hợp đa tín hiệu để giảm báo nhầm và luôn giữ lập trình viên làm trung tâm.”
          </p>
          <Compass className="w-8 h-8 text-[#818CF8] shrink-0 opacity-80" />
        </motion.div>
      </div>
    </div>
  );
};
