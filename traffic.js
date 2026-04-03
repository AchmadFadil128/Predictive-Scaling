import http from 'k6/http';
import { sleep } from 'k6';

function randomRange(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export const options = {
  vus: 1,
  duration: '72h',
};

export default function () {
  const hour = new Date().getHours();
  let baseReq = 0;

  if (hour >= 0 && hour < 6) {
    // Sangat rendah
    baseReq = randomRange(5, 20);
  } else if (hour >= 6 && hour < 9) {
    // Naik perlahan
    baseReq = randomRange(50, 150);
  } else if (hour >= 9 && hour < 12) {
    // Puncak pertama
    baseReq = randomRange(200, 500);
  } else if (hour >= 12 && hour < 14) {
    // Istirahat, sedikit turun
    baseReq = randomRange(80, 200);
  } else if (hour >= 14 && hour < 17) {
    // Puncak kedua
    baseReq = randomRange(300, 700);
  } else if (hour >= 17 && hour < 21) {
    // Menurun perlahan
    baseReq = randomRange(100, 300);
  } else {
    // 21–24: Rendah
    baseReq = randomRange(20, 80);
  }

  // Kirim semua request
  for (let i = 0; i < baseReq; i++) {
    http.get('http://nginx.local');
  }

   sleep(1);
}
