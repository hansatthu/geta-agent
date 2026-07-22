import { Controller, Post, Body, HttpException, HttpStatus } from '@nestjs/common';

@Controller('automation')
export class AutomationController {
  @Post('run')
  async runBot(@Body() body: { tool: string; keyword: string }) {
    const pythonBackendUrl = process.env.AUTO_TOOL_URL || 'http://localhost:8000';
    let endpoint = '';
    
    if (body.tool === 'group_crawler') {
      endpoint = '/api/facebook/run-crawl';
    } else if (body.tool === 'group_search_join') {
      endpoint = '/api/facebook/run-search-join';
    } else {
      throw new HttpException('Invalid tool specified', HttpStatus.BAD_REQUEST);
    }

    try {
      const response = await fetch(`${pythonBackendUrl}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          keyword: body.keyword,
        }),
      });

      if (!response.ok) {
        throw new Error(`Python backend error: ${response.statusText}`);
      }

      const data = await response.json();
      return data;
    } catch (err: any) {
      throw new HttpException(`Failed to run tool ${body.tool}: ${err.message}`, HttpStatus.INTERNAL_SERVER_ERROR);
    }
  }
}
