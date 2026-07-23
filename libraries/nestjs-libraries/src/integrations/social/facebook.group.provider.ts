import {
  AuthTokenDetails,
  ClientInformation,
  PostDetails,
  PostResponse,
  SocialProvider,
} from '@gitroom/nestjs-libraries/integrations/social/social.integrations.interface';
import { SocialAbstract } from '@gitroom/nestjs-libraries/integrations/social.abstract';
import { makeId } from '@gitroom/nestjs-libraries/services/make.is';
import { Integration } from '@prisma/client';
import { FacebookDto } from '@gitroom/nestjs-libraries/dtos/posts/providers-settings/facebook.dto';

export class FacebookGroupProvider extends SocialAbstract implements SocialProvider {
  identifier = 'facebook_group';
  name = 'FB Group (Bot)';
  isBetweenSteps = true;
  scopes = [];
  editor = 'normal' as const;
  dto = FacebookDto;
  override maxConcurrentJob = 1; // Playwright bot should run sequentially for stability

  maxLength() {
    return 63206; // Facebook limit
  }

  async externalUrl(url: string) {
    // For Facebook Group, the user enters the group URL.
    // We return it as-is, and the 'url' will be passed as 'instanceUrl' later.
    return {
      client_id: 'group_id',
      client_secret: 'group_secret',
    };
  }

  async refreshToken(refreshToken: string): Promise<AuthTokenDetails> {
    return {
      refreshToken: '',
      expiresIn: 0,
      accessToken: 'dummy_token',
      id: '',
      name: '',
      picture: '',
      username: '',
    };
  }

  async getPages(id: string) {
    return [];
  }

  async fetchPageInformation(accessToken: string, data: any) {
    const url = data?.url || 'group';
    const pageName = data?.pageName || '';
    
    return {
      id: url,
      name: url.split('/').filter(Boolean).pop() || 'Facebook Group',
      access_token: pageName ? `page:${pageName}` : 'bot_token',
      picture: 'https://upload.wikimedia.org/wikipedia/commons/b/b8/2021_Facebook_icon.svg',
      username: url,
    };
  }

  async generateAuthUrl(clientInformation?: ClientInformation) {
    const state = makeId(6);
    // When using custom integration with external info, we pass it via state
    // Postiz UI will handle opening this URL or directly redirecting.
    // We pass instanceUrl (the group URL) as 'code' so the backend gets it.
    return {
      url: `${process.env.FRONTEND_URL}/integrations/social/facebook_group?state=${state}&code=${encodeURIComponent(clientInformation?.instanceUrl || 'group')}&groupName=FacebookGroup`,
      codeVerifier: makeId(10),
      state,
    };
  }

  async authenticate(
    params: {
      code: string;
      codeVerifier: string;
      refresh?: string;
    },
    clientInformation?: ClientInformation
  ) {
    // For bot group, 'code' is the groupUrl.
    const groupUrl = params.code;
    const groupName = 'Facebook Group';
    
    return {
      id: groupUrl,
      name: groupName,
      accessToken: 'bot_token',
      refreshToken: 'bot_token',
      expiresIn: 999999999,
      picture: 'https://upload.wikimedia.org/wikipedia/commons/b/b8/2021_Facebook_icon.svg',
      username: groupUrl,
    };
  }

  async post(
    id: string,
    accessToken: string,
    postDetails: PostDetails[]
  ): Promise<PostResponse[]> {
    const pythonBackendUrl = process.env.AUTO_TOOL_URL || 'http://localhost:8000';
    
    const responses: PostResponse[] = [];
    
    let pageName = '';
    let profileType = 'user';
    if (accessToken.startsWith('page:')) {
      pageName = accessToken.replace('page:', '');
      profileType = 'page';
    }

    for (const post of postDetails) {
      const payload = {
        group_url: id,
        content: post.message,
        image_url: post.media?.length ? post.media[0].path : null,
        profile_type: profileType, 
        page_name: pageName,
      };

      try {
        const response = await fetch(`${pythonBackendUrl}/api/postiz/group-post`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(payload),
        });

        if (!response.ok) {
          throw new Error('Failed to send request to Auto-tool python backend');
        }

        const data = await response.json();
        responses.push({
          id: makeId(10),
          postId: makeId(10),
          releaseURL: id,
          status: 'success',
        });
      } catch (err: any) {
        throw new Error('Error connecting to Playwright bot: ' + err.message);
      }
    }
    
    return responses;
  }
}
