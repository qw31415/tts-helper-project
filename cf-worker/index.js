// Cloudflare Worker - HuggingFace TTS API 代理
// 将 Gradio API 转换为简单的 REST API

export default {
  async fetch(request, env) {
    // CORS headers
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };

    // 处理 OPTIONS 请求
    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }

    // 仅接受 POST 请求
    if (request.method !== 'POST') {
      return new Response('Method Not Allowed', {
        status: 405,
        headers: corsHeaders
      });
    }

    try {
      const { text, voice = 'ash', emotion = 'neutral' } = await request.json();

      if (!text) {
        return new Response(JSON.stringify({ error: 'Text is required' }), {
          status: 400,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' }
        });
      }

      const baseUrl = 'https://nihalgazi-text-to-speech-unlimited.hf.space';
      const sessionHash = crypto.randomUUID().replace(/-/g, '').substring(0, 12);

      // 步骤 1: 加入队列
      const joinResponse = await fetch(`${baseUrl}/gradio_api/queue/join?`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          data: [text, voice, emotion, true, null],
          event_data: null,
          fn_index: 0,
          trigger_id: 5,
          session_hash: sessionHash
        })
      });

      const joinData = await joinResponse.json();

      // 步骤 2: 监听数据流
      const dataUrl = `${baseUrl}/gradio_api/queue/data?session_hash=${sessionHash}`;
      const dataResponse = await fetch(dataUrl, {
        headers: { 'Accept': 'text/event-stream' }
      });

      // 解析 Server-Sent Events
      const reader = dataResponse.body.getReader();
      const decoder = new TextDecoder();
      let audioUrl = null;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.substring(6));

              // 完成事件包含音频 URL
              if (data.msg === 'process_completed' && data.output?.data) {
                const audioData = data.output.data[0];
                if (audioData?.url) {
                  audioUrl = baseUrl + audioData.url;
                  break;
                }
              }
            } catch (e) {
              // 忽略解析错误
            }
          }
        }

        if (audioUrl) break;
      }

      if (!audioUrl) {
        return new Response(JSON.stringify({ error: 'Failed to generate audio' }), {
          status: 500,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' }
        });
      }

      // 步骤 3: 获取音频文件
      const audioResponse = await fetch(audioUrl);
      const audioBlob = await audioResponse.arrayBuffer();

      return new Response(audioBlob, {
        headers: {
          ...corsHeaders,
          'Content-Type': 'audio/mpeg',
          'Content-Disposition': 'attachment; filename="tts.mp3"'
        }
      });

    } catch (error) {
      return new Response(JSON.stringify({ error: error.message }), {
        status: 500,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' }
      });
    }
  }
};
