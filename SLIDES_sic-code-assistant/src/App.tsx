import React, { useState } from 'react';
import { Background3D } from './components/Background3D';
import { SlideShell } from './components/SlideShell';
import { Slide01 } from './slides/Slide01';
import { Slide02 } from './slides/Slide02';
import { Slide03 } from './slides/Slide03';
import { Slide04 } from './slides/Slide04';
import { Slide05 } from './slides/Slide05';
import { Slide06 } from './slides/Slide06';
import { Slide07 } from './slides/Slide07';
import { Slide08 } from './slides/Slide08';
import { Slide09 } from './slides/Slide09';
import { Slide10 } from './slides/Slide10';
import { Slide11 } from './slides/Slide11';
import { Slide12 } from './slides/Slide12';
import { Slide13 } from './slides/Slide13';
import { Slide14 } from './slides/Slide14';
import { Slide15 } from './slides/Slide15';
import { Slide16 } from './slides/Slide16';
import { Slide17 } from './slides/Slide17';

const SLIDES: React.FC[] = [
  Slide01,
  Slide02,
  Slide03,
  Slide04,
  Slide05,
  Slide06,
  Slide07,
  Slide08,
  Slide09,
  Slide10,
  Slide11,
  Slide12,
  Slide13,
  Slide14,
  Slide15,
  Slide16,
  Slide17,
];

export const App: React.FC = () => {
  const [currentSlide, setCurrentSlide] = useState(1);
  const [bg3DEnabled, setBg3DEnabled] = useState(true);
  const ActiveSlide = SLIDES[currentSlide - 1] ?? Slide01;

  return (
    <main className="relative w-screen h-screen overflow-hidden bg-[#040712]">
      <Background3D currentSlide={currentSlide} enabled={bg3DEnabled} />
      <SlideShell
        currentSlide={currentSlide}
        totalSlides={SLIDES.length}
        onSelectSlide={setCurrentSlide}
        bg3DEnabled={bg3DEnabled}
        onToggleBg3D={() => setBg3DEnabled((v) => !v)}
      >
        <ActiveSlide />
      </SlideShell>
    </main>
  );
};

export default App;
