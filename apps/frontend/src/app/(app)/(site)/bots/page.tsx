'use client';

import React, { useState } from 'react';
import { useFetch } from '@gitroom/helpers/utils/custom.fetch';

export default function BotsPage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [keyword, setKeyword] = useState('');
  const fetch = useFetch();

  const runBot = async (botName: string) => {
    if (!keyword) {
      alert('Vui lòng nhập Keyword trước khi chạy!');
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const response = await fetch('/automation/run', {
        method: 'POST',
        body: JSON.stringify({
          tool: botName,
          keyword: keyword,
        }),
      });
      const data = await response.json();
      setResult(`Thành công! Phản hồi từ bot: ${JSON.stringify(data)}`);
    } catch (err: any) {
      setResult(`Lỗi: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-[20px] text-textColor">
      <h1 className="text-3xl font-bold mb-6">Geta Bots (Auto-tool)</h1>
      <p className="mb-6">Quản lý các tiến trình tự động Playwright chạy dưới nền.</p>

      <div className="mb-6 flex gap-4 items-center">
        <label className="font-semibold text-xl">Keyword chung:</label>
        <input 
          type="text" 
          value={keyword}
          onChange={(e) => setKeyword(e.target.value)}
          placeholder="Nhập từ khoá (vd: marketing, mua bán...)"
          className="border border-gray-400 bg-transparent px-4 py-2 rounded-md outline-none w-[300px]"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Bot 1: Group Crawler */}
        <div className="border border-tableBorder rounded-lg p-6 bg-secondary">
          <h2 className="text-2xl font-semibold mb-2">Group Crawler</h2>
          <p className="mb-4 text-gray-400">Tự động tìm và quét các nhóm Facebook dựa trên từ khoá. Playwright sẽ mở trình duyệt để lấy thông tin.</p>
          <button 
            disabled={loading}
            onClick={() => runBot('group_crawler')}
            className="bg-primary text-white px-6 py-2 rounded-md font-medium hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Đang chạy...' : 'Chạy Crawler'}
          </button>
        </div>

        {/* Bot 2: Auto Join Group */}
        <div className="border border-tableBorder rounded-lg p-6 bg-secondary">
          <h2 className="text-2xl font-semibold mb-2">Auto Join Group</h2>
          <p className="mb-4 text-gray-400">Tự động tìm kiếm và xin tham gia vào các nhóm liên quan đến từ khoá của bạn.</p>
          <button 
            disabled={loading}
            onClick={() => runBot('group_search_join')}
            className="bg-primary text-white px-6 py-2 rounded-md font-medium hover:opacity-90 disabled:opacity-50"
          >
            {loading ? 'Đang chạy...' : 'Chạy Auto Join'}
          </button>
        </div>
      </div>

      {result && (
        <div className="mt-8 p-4 border border-green-500 bg-green-500/10 text-green-500 rounded-md">
          {result}
        </div>
      )}
    </div>
  );
}
