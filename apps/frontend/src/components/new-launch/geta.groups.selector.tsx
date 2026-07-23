'use client';

import React, { useEffect, useState } from 'react';
import clsx from 'clsx';
import { Users, ExternalLink, RefreshCw } from 'lucide-react';
import { useToaster } from '@gitroom/react/toaster/toaster';

interface Group {
  name: string;
  url: string;
}

interface GetaGroupsSelectorProps {
  onSelectionChange: (selectedUrls: string[]) => void;
  selectedUrls: string[];
}

export const GetaGroupsSelector: React.FC<GetaGroupsSelectorProps> = ({ onSelectionChange, selectedUrls }) => {
  const [groups, setGroups] = useState<Group[]>([]);
  const [loading, setLoading] = useState(false);
  const toaster = useToaster();

  const fetchGroups = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/api/facebook/joined-groups');
      const data = await res.json();
      if (data.status === 'success') {
        setGroups(data.data || []);
      }
    } catch (err) {
      console.error('Failed to fetch Geta groups', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGroups();
  }, []);

  const toggleGroup = (url: string) => {
    if (selectedUrls.includes(url)) {
      onSelectionChange(selectedUrls.filter((u) => u !== url));
    } else {
      onSelectionChange([...selectedUrls, url]);
    }
  };

  const toggleAll = () => {
    if (selectedUrls.length === groups.length && groups.length > 0) {
      onSelectionChange([]);
    } else {
      onSelectionChange(groups.map((g) => g.url));
    }
  };

  return (
    <div className="bg-[#1D1D27] p-4 rounded-xl border border-newBorder shadow-sm space-y-3 mt-4 mb-2">
      <div className="flex justify-between items-center text-white">
        <h3 className="text-sm font-bold flex items-center gap-2">
          <Users size={16} className="text-[#622FF6]" />
          Nhóm Facebook đã tham gia (Sub-agent)
        </h3>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={fetchGroups}
            disabled={loading}
            className="p-1.5 hover:bg-slate-700 rounded-lg text-slate-400 hover:text-white transition-colors"
            title="Làm mới"
          >
            <RefreshCw size={14} className={clsx(loading && 'animate-spin')} />
          </button>
          <button
            type="button"
            onClick={toggleAll}
            className="text-xs font-semibold px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded-md transition-colors"
          >
            {selectedUrls.length === groups.length && groups.length > 0 ? 'Bỏ chọn hết' : 'Chọn tất cả'}
          </button>
        </div>
      </div>

      {groups.length > 0 ? (
        <div className="max-h-48 overflow-y-auto rounded-lg border border-newBorder scrollbar scrollbar-thumb-newColColor scrollbar-track-newBgColorInner">
          <div className="flex flex-col">
            {groups.map((g, idx) => (
              <label
                key={idx}
                className={clsx(
                  "flex items-center gap-3 p-2.5 cursor-pointer transition-colors border-b border-newBorder last:border-b-0 hover:bg-slate-800/50",
                  selectedUrls.includes(g.url) && "bg-slate-800"
                )}
              >
                <input
                  type="checkbox"
                  checked={selectedUrls.includes(g.url)}
                  onChange={() => toggleGroup(g.url)}
                  className="w-4 h-4 accent-[#622FF6] cursor-pointer"
                />
                <div className="flex-1 flex justify-between items-center text-sm">
                  <span className="font-semibold text-white">{g.name || 'Không rõ tên'}</span>
                  <a
                    href={g.url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-slate-400 hover:text-[#622FF6] flex items-center"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <ExternalLink size={14} />
                  </a>
                </div>
              </label>
            ))}
          </div>
        </div>
      ) : (
        <div className="text-center p-4 text-slate-500 text-xs">
          {loading ? 'Đang tải...' : 'Chưa có dữ liệu nhóm đã tham gia. Hãy chắc chắn Geta Claw AI đang chạy.'}
        </div>
      )}
    </div>
  );
};
