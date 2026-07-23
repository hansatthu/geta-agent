'use client';

import { FC, useState } from 'react';
import { Button } from '@gitroom/react/form/button';
import { Input } from '@gitroom/react/form/input';
import { useT } from '@gitroom/react/translation/get.transation.service.client';
import { ContinueProviderProps } from '../with-continue-provider';

export const FacebookGroupContinue: FC<ContinueProviderProps> = ({ onSave, isSaving }) => {
  const t = useT();
  const [url, setUrl] = useState('');
  const [pageName, setPageName] = useState('');

  return (
    <div className="flex flex-col gap-[16px]">
      <div className="text-sm font-medium mb-[8px]">
        {t('facebook_group_url_prompt', 'Please enter your Facebook Group URL')}
      </div>
      <Input
        type="url"
        placeholder="https://www.facebook.com/groups/..."
        value={url}
        onChange={(e) => setUrl(e.target.value)}
      />
      <div className="text-sm font-medium mb-[8px]">
        {t('facebook_page_name_prompt', 'Fanpage Name (optional, if you want to post as a Page)')}
      </div>
      <Input
        type="text"
        placeholder={t('facebook_page_name_placeholder', 'Enter your exact Page name')}
        value={pageName}
        onChange={(e) => setPageName(e.target.value)}
      />
      <div className="flex justify-end mt-[16px]">
        <Button
          onClick={() => onSave({ url, pageName })}
          disabled={!url || isSaving}
          className="min-w-[120px]"
        >
          {isSaving ? t('saving', 'Saving...') : t('save', 'Save')}
        </Button>
      </div>
    </div>
  );
};
