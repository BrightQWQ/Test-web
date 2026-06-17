<template>
  <tr class="animate-pulse">
    <td
      v-for="n in columns"
      :key="n"
      class="px-4 py-3"
    >
      <div
        class="h-3 bg-slate-200 rounded"
        :class="n === columns ? 'w-16 ml-auto' : 'w-full'"
      />
    </td>
  </tr>
</template>

<script setup lang="ts">
defineProps<{
  columns: number
}>()
</script>
