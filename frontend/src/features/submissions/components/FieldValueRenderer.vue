<template>
  <div>
    <!-- 文件类型 -->
    <div v-if="isFileValue(value)">
      <div class="flex items-center gap-2 mb-2 min-w-0">
        <span class="text-lg shrink-0">{{ fileIcon(value.type) }}</span>
        <span class="text-sm break-all min-w-0">{{ value.filename || value.url?.split('/').pop() }}</span>
        <a
          :href="value.url"
          target="_blank"
          class="text-xs text-primary hover:underline shrink-0"
        >下载</a>
      </div>
      <video
        v-if="value.type?.startsWith('video/')"
        :src="fullUrl(value.url)"
        controls
        class="w-full max-h-[400px] rounded mx-auto"
      />
      <AudioWaveform
        v-else-if="value.type?.startsWith('audio/')"
        :url="fullUrl(value.url)"
        class="w-full"
      />
      <img
        v-else-if="value.type?.startsWith('image/')"
        :src="fullUrl(value.url)"
        class="max-h-[400px] rounded object-contain max-w-full mx-auto"
      >
    </div>

    <!-- 视频剪辑 -->
    <div
      v-else-if="isVideoEditorValue(value)"
      class="space-y-2"
    >
      <div class="flex items-center gap-2 mb-2 min-w-0">
        <span class="text-lg shrink-0">{{ fileIcon(value.video?.type) }}</span>
        <span class="text-sm break-all min-w-0">{{ value.video?.filename || value.video?.url?.split('/').pop() }}</span>
        <a
          :href="value.video?.url"
          target="_blank"
          class="text-xs text-primary hover:underline shrink-0"
        >下载</a>
      </div>
      <video
        v-if="value.video?.type?.startsWith('video/')"
        :src="fullUrl(value.video?.url)"
        controls
        class="w-full max-h-[400px] rounded mx-auto"
      />
      <div
        v-if="value.segments?.length"
        class="text-xs text-text-secondary"
      >
        片段：{{ value.segments.map((s: any) => formatTime(s.start) + '-' + formatTime(s.end)).join(', ') }}
      </div>
      <div
        v-if="value.audio_mode"
        class="text-xs text-text-secondary"
      >
        音频：{{ value.audio_mode === 'keep' ? '保留原声' : value.audio_mode === 'mute' ? '静音' : '视频黑屏' }}
      </div>
    </div>

    <!-- 时间轴标记 -->
    <div
      v-else-if="Array.isArray(value) && value.length && value[0]?.timestamp !== undefined"
      class="space-y-1"
    >
      <div
        v-for="(item, idx) in value"
        :key="idx"
        class="text-sm flex gap-2"
      >
        <span class="text-primary font-mono">{{ formatTime(item.timestamp) }}</span>
        <span>{{ item.label }}</span>
      </div>
    </div>

    <!-- AI 交流结果（Gemini / Qwen 多轮对话） -->
    <div
      v-else-if="isAIResponse(value)"
      class="space-y-3 max-w-full"
    >
      <div
        v-for="(msg, idx) in aiMessages(value)"
        :key="idx"
        class="space-y-2 p-3 bg-white rounded-lg border border-slate-100 break-words"
      >
        <div class="flex items-center justify-between">
          <span class="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded">对话 {{ idx + 1 }}</span>
          <span class="text-xs text-text-secondary">{{ msg.model }}</span>
        </div>
        <div>
          <span class="text-xs text-text-secondary">用户：</span>
          <span class="text-sm break-all whitespace-pre-wrap">{{ msg.prompt }}</span>
        </div>
        <div>
          <span class="text-xs text-text-secondary">AI：</span>
          <span class="text-sm whitespace-pre-wrap break-all">{{ msg.response }}</span>
        </div>
      </div>
    </div>

    <!-- AI 对话（chat 字段） -->
    <div
      v-else-if="isChatMessages(value)"
      class="space-y-3 max-w-full"
    >
      <div
        v-for="(msg, idx) in value"
        :key="idx"
        class="space-y-1 p-3 bg-white rounded-lg border border-slate-100 break-words"
      >
        <div class="flex items-center justify-between">
          <span class="text-xs font-medium text-text-secondary">对话 {{ idx + 1 }}</span>
        </div>
        <div>
          <span class="text-xs text-text-secondary">用户：</span>
          <span class="text-sm break-all">{{ msg.user }}</span>
        </div>
        <div>
          <span class="text-xs text-text-secondary">AI：</span>
          <span class="text-sm whitespace-pre-wrap break-all">{{ msg.ai }}</span>
        </div>
      </div>
    </div>

    <!-- Lyria 生成结果 -->
    <div
      v-else-if="isLyriaValue(value)"
      class="space-y-3"
    >
      <!-- 当前未保留的内容 -->
      <div
        v-if="value.prompt || lyriaVersions(value).length"
        class="space-y-2"
      >
        <div
          v-if="value.song_name"
          class="text-xs"
        >
          <span class="text-text-secondary">歌名：</span>{{ value.song_name }}
        </div>
        <div
          v-if="value.model"
          class="text-xs"
        >
          <span class="text-text-secondary">模型：</span>{{ value.model }}
        </div>
        <div
          v-if="value.output_format"
          class="text-xs"
        >
          <span class="text-text-secondary">格式：</span>{{ value.output_format }}
        </div>
        <div
          v-if="value.prompt"
          class="text-xs"
        >
          <span class="text-text-secondary">提示词：</span>
          <p class="whitespace-pre-wrap break-all">
            {{ value.prompt }}
          </p>
        </div>
      </div>

      <!-- 当前版本 -->
      <div
        v-if="lyriaVersions(value).length"
        class="space-y-3"
      >
        <div
          v-for="(version, idx) in lyriaVersions(value)"
          :key="idx"
          class="card p-3 space-y-2"
        >
          <span class="text-xs font-medium text-text-secondary">版本 {{ idx + 1 }}</span>
          <AudioWaveform
            v-if="version.audio_url"
            :url="fullUrl(version.audio_url)"
            class="w-full"
          />
          <details
            v-if="version.text"
            class="bg-slate-50 rounded-lg group"
          >
            <summary class="text-xs font-medium py-2 px-3 cursor-pointer list-none flex items-center justify-between select-none">
              <span>歌词/描述</span>
              <svg
                class="w-3.5 h-3.5 text-text-secondary transition-transform group-open:rotate-180"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M19 9l-7 7-7-7"
                />
              </svg>
            </summary>
            <div class="px-3 pb-3">
              <pre class="text-xs whitespace-pre-wrap break-all">{{ version.text }}</pre>
            </div>
          </details>
        </div>
      </div>

      <!-- 向后兼容：旧格式直接 audio_url -->
      <AudioWaveform
        v-else-if="value.audio_url"
        :url="fullUrl(value.audio_url)"
        class="w-full"
      />
      <pre
        v-else-if="value.text"
        class="text-xs whitespace-pre-wrap break-all"
      >{{ value.text }}</pre>

      <!-- 已保留的 sessions -->
      <div
        v-if="value.sessions?.length"
        class="space-y-3"
      >
        <div class="text-xs font-medium text-text-secondary">
          已保留记录（{{ value.sessions.length }}）
        </div>
        <div
          v-for="(session, sIdx) in value.sessions"
          :key="sIdx"
          class="card p-3 space-y-3"
        >
          <details class="group">
            <summary class="cursor-pointer list-none flex items-center justify-between select-none">
              <div class="flex items-center gap-2 min-w-0">
                <span class="text-xs font-medium text-text-secondary shrink-0">#{{ sIdx + 1 }}</span>
                <span class="text-sm truncate">{{ session.song_name || '未命名' }}</span>
              </div>
              <svg
                class="w-4 h-4 text-text-secondary transition-transform group-open:rotate-180 shrink-0"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  stroke-linecap="round"
                  stroke-linejoin="round"
                  stroke-width="2"
                  d="M19 9l-7 7-7-7"
                />
              </svg>
            </summary>
            <div class="mt-3 space-y-3">
              <div class="space-y-1">
                <div
                  v-if="session.song_name"
                  class="text-xs"
                >
                  <span class="text-text-secondary">歌名：</span>{{ session.song_name }}
                </div>
                <div class="text-xs">
                  <span class="text-text-secondary">模型：</span>{{ session.model }}
                </div>
                <div class="text-xs">
                  <span class="text-text-secondary">格式：</span>{{ session.output_format }}
                </div>
                <div class="text-xs">
                  <span class="text-text-secondary">提示词：</span>
                  <p class="whitespace-pre-wrap break-all">
                    {{ session.prompt }}
                  </p>
                </div>
              </div>
              <div
                v-for="(version, vIdx) in session.versions"
                :key="vIdx"
                class="bg-slate-50 rounded-lg p-3 space-y-2 border border-slate-100"
              >
                <span class="text-xs font-medium text-text-secondary">版本 {{ vIdx + 1 }}</span>
                <AudioWaveform
                  v-if="version.audio_url"
                  :url="fullUrl(version.audio_url)"
                  class="w-full"
                />
                <details
                  v-if="version.text"
                  class="bg-white rounded-lg group border border-slate-100"
                >
                  <summary class="text-xs font-medium py-2 px-3 cursor-pointer list-none flex items-center justify-between select-none">
                    <span>歌词/描述</span>
                    <svg
                      class="w-3.5 h-3.5 text-text-secondary transition-transform group-open:rotate-180"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M19 9l-7 7-7-7"
                      />
                    </svg>
                  </summary>
                  <div class="px-3 pb-3">
                    <pre class="text-xs whitespace-pre-wrap break-all">{{ version.text }}</pre>
                  </div>
                </details>
              </div>
            </div>
          </details>
        </div>
      </div>
    </div>

    <!-- 评分 -->
    <div v-else-if="typeof value === 'number' && value >= 1 && value <= 10">
      <div class="flex items-center gap-1">
        <span
          v-for="n in Math.floor(value)"
          :key="n"
          class="text-lg text-yellow-400"
        >★</span>
        <span
          v-for="n in (10 - Math.floor(value))"
          :key="n"
          class="text-lg text-slate-200"
        >★</span>
        <span class="text-sm text-text-secondary ml-1">{{ value }}</span>
      </div>
    </div>

    <!-- 普通对象：键值对卡片 -->
    <div
      v-else-if="value && typeof value === 'object' && !Array.isArray(value)"
      class="space-y-1"
    >
      <div
        v-for="(v, k) in value"
        :key="k"
        class="flex gap-2 text-sm min-w-0"
      >
        <span class="text-text-secondary shrink-0">{{ k }}：</span>
        <span class="break-all min-w-0">{{ formatSimpleValue(v) }}</span>
      </div>
    </div>

    <!-- 普通文本/其他 -->
    <div
      v-else
      class="text-sm whitespace-pre-wrap break-all"
    >
      {{ formatSimpleValue(value) }}
    </div>
  </div>
</template>

<script setup lang="ts">
import AudioWaveform from '@/shared/ui/AudioWaveform.vue'
import {
  isFileValue, isVideoEditorValue, isAIResponse, aiMessages,
  isChatMessages, isLyriaValue, fullUrl, fileIcon, formatTime, formatSimpleValue,
} from '@/shared/utils/valueHelpers'

function lyriaVersions(value: any): Array<{ audio_url: string; text: string }> {
  if (value.versions && Array.isArray(value.versions)) {
    return value.versions
  }
  if (value.audio_url) {
    return [{ audio_url: value.audio_url, text: value.text || '' }]
  }
  return []
}

defineProps<{
  value: any
  fieldKey?: string
}>()
</script>
