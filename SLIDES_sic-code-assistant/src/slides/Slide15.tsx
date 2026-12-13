import React from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle2, ShieldCheck, XCircle } from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';

const LIMITATIONS = [
  {
    title: 'Phạm vi đơn hàm (512 token)',
    detail: 'Mô hình chỉ đọc từng hàm độc lập, chưa có phân tích luồng dữ liệu liên hàm (inter-procedural taint).',
  },
  {
    title: 'Nhiễu nhãn CVEfixes & Overconfidence',
    detail: 'eval_loss tăng đẩy xác suất sát 0/1 (ngưỡng val 0.05), làm giảm độ nhạy XAI trên các ca bão hòa Softmax.',
  },
  {
    title: 'Precision mức hàm còn thấp (~0.42–0.46)',
    detail: 'Khi quét ngoài tập huấn luyện (Top-20 WebGoat) vẫn còn nhiều báo nhầm (18/20 FP).',
  },
  {
    title: 'Tốc độ CPU & Phạm vi Sandbox',
    detail: 'Suy luận CPU ~257 ms/hàm; bước chạy kiểm chứng sandbox tự động hiện mới hỗ trợ pytest (Python).',
  },
];

const MITIGATIONS = [
  {
    num: '01',
    title: 'Phân tầng cảnh báo & Top-N',
    detail: 'Ghim nhóm HIGH đồng thuận (model+semgrep, Precision 89.1%–100%) lên đầu danh sách và giới hạn Top-N rủi ro cao.',
  },
  {
    num: '02',
    title: 'Cache code_hash + 2 đợt + Nút Hủy',
    detail: 'Trả kết quả Semgrep ngay ở đợt 1, tái sử dụng kết quả hàm không đổi qua SHA-256 và cho phép hủy quét tức thì.',
  },
  {
    num: '03',
    title: 'Human-in-the-loop tuyệt đối',
    detail: 'Định vị là trợ lý hỗ trợ rà soát: yêu cầu dev xác nhận giả định trước khi sinh test, không bao giờ tự ý sửa code.',
  },
];

export const Slide15: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="06 · Đánh giá"
        slideCode="15"
        title="Hạn chế trung thực & Cách sản phẩm giảm thiểu"
        subtitle="Nhìn thẳng 4 giới hạn kỹ thuật của mô hình mức hàm để thiết kế 3 cơ chế kiểm soát thực tế."
        accent="amber"
      />

      <div className="grid grid-cols-12 gap-7 flex-1 min-h-0">
        {/* Left: 4 Limitations */}
        <motion.div
          initial={{ opacity: 0, x: -16 }}
          animate={{ opacity: 1, x: 0 }}
          className="col-span-7 glass-card-strong rounded-3xl p-7 border border-[#FB7185]/35 flex flex-col justify-between"
        >
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-[#FB7185]/15 border border-[#FB7185]/40 flex items-center justify-center text-[#FB7185]">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
                4 hạn chế kỹ thuật hiện tại
              </h3>
            </div>
            <span className="font-mono text-[15px] text-[#FDA4AF]">Honest Engineering</span>
          </div>

          <div className="space-y-4 flex-1 flex flex-col justify-center">
            {LIMITATIONS.map((lim, idx) => (
              <motion.div
                key={lim.title}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.08 + idx * 0.06 }}
                className="rounded-2xl bg-slate-900/80 border border-slate-800 p-5 flex items-start gap-3.5"
              >
                <XCircle className="w-6 h-6 text-[#FB7185] shrink-0 mt-1" />
                <div>
                  <h4 className="font-display text-[22px] font-bold text-[#F8FAFC] leading-snug">
                    {lim.title}
                  </h4>
                  <p className="text-[19.5px] leading-snug text-[#CBD5E1] mt-1">
                    {lim.detail}
                  </p>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Right: 3 Product Mitigations */}
        <motion.div
          initial={{ opacity: 0, x: 16 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.08 }}
          className="col-span-5 glass-card-strong rounded-3xl p-7 border border-[#34D399]/40 flex flex-col justify-between"
        >
          <div className="flex items-center gap-3 mb-3">
            <div className="w-11 h-11 rounded-xl bg-[#34D399]/15 border border-[#34D399]/40 flex items-center justify-center text-[#34D399]">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="font-display text-[28px] font-bold text-[#F8FAFC]">
              3 cơ chế giảm thiểu
            </h3>
          </div>

          <div className="space-y-5 flex-1 flex flex-col justify-center">
            {MITIGATIONS.map((m, idx) => (
              <motion.div
                key={m.num}
                initial={{ opacity: 0, x: 14 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.14 + idx * 0.08 }}
                className="rounded-2xl bg-[#34D399]/10 border border-[#34D399]/35 p-5 flex items-start gap-4"
              >
                <span className="font-mono text-[18px] font-bold px-3 py-1 rounded-lg bg-[#34D399]/20 text-[#34D399] tabular-nums shrink-0">
                  {m.num}
                </span>
                <div>
                  <div className="font-display text-[23px] font-bold text-[#F8FAFC] flex items-center gap-2 leading-snug">
                    <span>{m.title}</span>
                    <CheckCircle2 className="w-5 h-5 text-[#34D399] shrink-0" />
                  </div>
                  <p className="text-[19.5px] leading-snug text-[#E2E8F0] mt-1.5">
                    {m.detail}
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
