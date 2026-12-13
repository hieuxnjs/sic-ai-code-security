import React from 'react';
import { motion } from 'framer-motion';
import {
  CheckCircle2,
  Container,
  EyeOff,
  HardDrive,
  ShieldCheck,
  Terminal,
} from 'lucide-react';
import { SlideHeader } from '../components/SlideHeader';
import { TiltCard } from '../components/TiltCard';

const LAYERS = [
  {
    layer: 'LỚP 01',
    icon: HardDrive,
    title: 'Quét 100% Local',
    badge: '127.0.0.1:8000 · RAM 4 GB',
    desc: 'Không gửi mã nguồn workspace ra Internet; ai-service chỉ bind nội bộ 127.0.0.1:8000 và giới hạn bộ nhớ 4 GB.',
    accent: 'border-[#38BDF8]/45 bg-[#38BDF8]/12 text-[#38BDF8]',
  },
  {
    layer: 'LỚP 02',
    icon: EyeOff,
    title: 'Kiểm soát LLM & Lọc Bí mật',
    badge: 'secrets_filter.py · ai-service/.env',
    desc: 'Chỉ gọi LLM khi dev chủ động bấm; tự động lọc chuỗi bí mật trước khi gửi; LLM_API_KEY đặt tập trung ở ai-service/.env.',
    accent: 'border-[#818CF8]/45 bg-[#818CF8]/12 text-[#A5B4FC]',
  },
  {
    layer: 'LỚP 03',
    icon: Container,
    title: 'Docker Sandbox cô lập tuyệt đối',
    badge: '--network none · 256 MB · 0.5 CPU · 10s',
    desc: 'Image sic-sandbox-python:latest chạy code test LLM sinh trong container ngắt mạng hoàn toàn, giới hạn tài nguyên & timeout 10s.',
    accent: 'border-[#34D399]/50 bg-[#34D399]/12 text-[#34D399]',
  },
  {
    layer: 'LỚP 04',
    icon: ShieldCheck,
    title: 'Độ tin cậy kỹ thuật & Kiểm thử',
    badge: '29 passed · ai-service/tests/',
    desc: 'Lỗi LLM trả 429/503 hoàn toàn không ảnh hưởng luồng quét chính; bộ kiểm thử tự động xác nhận đạt 29 passed.',
    accent: 'border-[#FBBF24]/45 bg-[#FBBF24]/12 text-[#FBBF24]',
  },
];

const INSTALL_STEPS = [
  '1. Đặt checkpoint E4 & cấu hình .env',
  '2. Build sandbox image & docker compose up --build',
  '3. Cài file .vsix vào VS Code & bấm Scan',
];

export const Slide14: React.FC = () => {
  return (
    <div className="w-full h-full flex flex-col">
      <SlideHeader
        section="05 · Bảo mật"
        slideCode="14"
        title="An toàn, Quyền riêng tư & Triển khai Docker"
        subtitle="Thiết kế phòng thủ 4 lớp tách biệt luồng local và sandbox cô lập, đóng gói trọn bộ để cài nhanh trên máy sạch."
        accent="emerald"
      />

      <div className="flex-1 flex flex-col justify-between gap-5 min-h-0">
        {/* 2x2 CSS 3D Depth Tilt Cards */}
        <div className="grid grid-cols-2 gap-6 flex-1 min-h-0">
          {LAYERS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <motion.div
                key={item.layer}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.08 * idx, type: 'spring', stiffness: 170, damping: 24 }}
                className="h-full"
              >
                <TiltCard className="h-full" maxTilt={4.5}>
                  <div className="h-full glass-card-strong rounded-3xl p-7 flex flex-col justify-between gap-4 border border-slate-700/70 hover:border-[#34D399]/50 transition">
                    <div className="flex items-center justify-between gap-4">
                      <div className="flex items-center gap-4">
                        <div className={`w-13 h-13 p-3 rounded-2xl border flex items-center justify-center shrink-0 ${item.accent}`}>
                          <Icon className="w-7 h-7" />
                        </div>
                        <div>
                          <span className="font-mono text-[15px] tracking-[0.18em] text-[#94A3B8]">
                            {item.layer}
                          </span>
                          <h3 className="font-display text-[28px] font-bold text-[#F8FAFC] leading-tight">
                            {item.title}
                          </h3>
                        </div>
                      </div>
                    </div>

                    <p className="text-[20.5px] leading-relaxed text-[#E2E8F0]">
                      {item.desc}
                    </p>

                    <div>
                      <span className={`inline-flex px-4 py-1.5 rounded-full border font-mono text-[16px] font-bold ${item.accent}`}>
                        {item.badge}
                      </span>
                    </div>
                  </div>
                </TiltCard>
              </motion.div>
            );
          })}
        </div>

        {/* Bottom: 3-Step Clean Machine Deployment Strip */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.24 }}
          className="glass-card-strong rounded-2xl px-6 py-4 border border-[#34D399]/35"
        >
          <div className="flex items-center gap-2.5 font-mono text-[16px] font-bold uppercase tracking-wider text-[#34D399] mb-3">
            <Terminal className="w-5 h-5" />
            <span>3 BƯỚC CÀI ĐẶT NHANH TRÊN MÁY SẠCH</span>
          </div>

          <div className="grid grid-cols-3 gap-4">
            {INSTALL_STEPS.map((step) => (
              <div
                key={step}
                className="flex items-center gap-3 rounded-xl bg-slate-900/90 border border-slate-800 px-4 py-3 font-mono text-[17.5px] text-[#F8FAFC] font-semibold"
              >
                <CheckCircle2 className="w-5 h-5 text-[#34D399] shrink-0" />
                <span>{step}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  );
};
