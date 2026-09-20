'use strict';
const $ = id => document.getElementById(id);
const form = $('studio-form');
const tabs = [...document.querySelectorAll('[role="tab"]')];
function chooseTab(button, focus = false) {
  tabs.forEach(tab => {
    const active = tab === button;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    $(tab.getAttribute('aria-controls')).hidden = !active;
  });
  if (focus) button.focus();
}
tabs.forEach((tab, i) => {
  tab.addEventListener('click', () => chooseTab(tab));
  tab.addEventListener('keydown', e => {
    let next;
    if (e.key === 'ArrowRight') next = (i + 1) % tabs.length;
    if (e.key === 'ArrowLeft') next = (i + tabs.length - 1) % tabs.length;
    if (e.key === 'Home') next = 0;
    if (e.key === 'End') next = tabs.length - 1;
    if (next !== undefined) { e.preventDefault(); chooseTab(tabs[next], true); }
  });
});
function params() {
  return { video_subject: $('subject').value.trim(), video_script: $('script').value.trim(),
    video_terms: $('terms').value.split(',').map(v => v.trim()).filter(Boolean),
    video_language: $('language').value, video_aspect: form.elements.aspect.value,
    video_source: $('source').value, video_fit_mode: $('fit').value,
    video_clip_duration: Number($('duration').value), video_concat_mode: $('concat').value,
    video_transition_mode: $('transition').value, video_count: 1,
    voice_name: $('voice').value, voice_rate: Number($('rate').value), voice_volume: 1,
    bgm_type: $('music').value, bgm_volume: Number($('music-volume').value) / 100,
    subtitle_enabled: $('subtitle-enabled').checked, subtitle_position: $('position').value,
    font_name: 'MicrosoftYaHeiBold.ttc', font_size: Number($('font-size').value),
    text_fore_color: $('text-color').value, stroke_color: $('stroke-color').value,
    stroke_width: 1.5, text_background_color: $('subtitle-background').checked ? '#000000' : false,
    video_script_prompt: $('requirements').value.trim(), paragraph_number: 1 };
}
function render() {
  const p = params(), ratio = p.video_aspect;
  $('word-count').textContent = `${[...p.video_script].length} 字`;
  $('rate-label').textContent = `${p.voice_rate.toFixed(1)}×`;
  $('volume-label').textContent = `${Math.round(p.bgm_volume * 100)}%`;
  $('font-label').textContent = `${p.font_size} px`;
  const widths = {'9:16':135,'16:9':360,'1:1':240};
  $('preview-frame').style.aspectRatio = ratio.replace(':','/');
  $('preview-frame').style.width = widths[ratio]+'px';
  $('resolution').textContent = {'9:16':'1080 × 1920','16:9':'1920 × 1080','1:1':'1080 × 1080'}[ratio];
  $('preview-photo').style.objectFit = p.video_fit_mode;
  const s = $('preview-subtitle');
  s.hidden = !p.subtitle_enabled;
  s.textContent = (p.video_script || '你的故事，从这里开始。').split(/[。！？\n.!?]/).find(Boolean)?.slice(0,40) || '你的故事，从这里开始。';
  const frameWidth = $('preview-frame').getBoundingClientRect().width;
  s.style.fontSize = `${Math.max(10, p.font_size * frameWidth / (ratio === '16:9' ? 1920 : 1080))}px`;
  s.style.color = p.text_fore_color;
  s.style.textShadow = `1px 1px 1px ${p.stroke_color}, -1px -1px 1px ${p.stroke_color}`;
  s.style.background = p.text_background_color ? 'rgba(0,0,0,.6)' : 'transparent';
  s.style.top = p.subtitle_position === 'top' ? '10%' : p.subtitle_position === 'center' ? '50%' : 'auto';
  s.style.bottom = p.subtitle_position === 'bottom' ? '10%' : 'auto';
  s.style.transform = p.subtitle_position === 'center' ? 'translateY(-50%)' : 'none';
  $('summary').textContent = `${{'9:16':'竖屏','16:9':'横屏','1:1':'方形'}[ratio]} ${ratio} · ${$('voice').selectedOptions[0].textContent.split(' · ')[0]}配音 · ${p.subtitle_enabled?'开启':'关闭'}字幕`;
}
form.addEventListener('input',render); form.addEventListener('change',render);
window.addEventListener('resize', render);
$('load-example').addEventListener('click', () => {
  if (($('subject').value.trim() || $('script').value.trim()) && !window.confirm('载入示例会替换当前主题和文案，继续吗？')) return;
  $('subject').value = '一座城市的清晨';
  $('script').value = '天还没亮，一座城市已经醒来。\n\n第一班地铁穿过隧道，早餐摊升起热气，街角的小店打开了门。\n\n那些看似平凡的日常，正是生活向前的力量。新的一天，从一个小小的开始出发。';
  $('terms').value = 'city, sunrise, morning, street';
  $('feedback').textContent = '已载入预置示例文案，可自由编辑；未调用 AI 服务。'; render();
});
let imageUrl;
$('preview-image').addEventListener('change', () => {
  const file = $('preview-image').files[0];
  if (!file) return;
  if (!file.type.startsWith('image/') || file.size > 20 * 1024 * 1024) { $('feedback').textContent = '请选择不超过 20 MB 的图片。'; $('preview-image').value=''; return; }
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  imageUrl = URL.createObjectURL(file); $('preview-photo').src = imageUrl;
  $('preview-photo').hidden = false; $('preview-empty').hidden = true; $('remove-image').hidden = false;
});
$('remove-image').addEventListener('click', () => {
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  imageUrl = undefined; $('preview-photo').removeAttribute('src'); $('preview-photo').hidden = true;
  $('preview-empty').hidden = false; $('remove-image').hidden = true; $('preview-image').value='';
});
form.addEventListener('submit', e => {
  e.preventDefault(); const data = params();
  if (!data.video_subject && !data.video_script) { $('feedback').textContent='请先填写主题或文案，再导出创作方案。'; $('subject').focus(); return; }
  const blob = new Blob([JSON.stringify([data], null, 2)], {type:'application/json'});
  const url=URL.createObjectURL(blob), link=document.createElement('a');
  link.href=url; link.download='good-flow-tasks.json'; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('feedback').textContent = '创作方案已导出。可在完整应用中通过 CLI 的 --batch-file 参数使用；预览图片不包含在方案内。';
});
render();
