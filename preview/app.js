'use strict';
const $ = id => document.getElementById(id);
const form = $('studio-form');
const example = window.GOODFLOW_LUOYANG;
let exampleLoaded = false;
let formDirty = false;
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
    video_script_prompt: $('requirements').value.trim(), paragraph_number: exampleLoaded ? 5 : 1 };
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
  const local = p.video_source === 'local';
  $('source-help').textContent = local ? '使用按分镜制作的本地视频或图像素材。参考片中的地图、器物、文字和纸片动效需要单独制作，随机图库无法复现。' : '在线素材需在完整应用配置服务密钥；图库搜索不能原样复现参考片。';
  $('export-plan').textContent = local ? '导出分镜方案' : '导出创作方案';
  $('export-help').textContent = local ? '导出文案、参数与分镜提示词。此文件是制作方案，需准备本地素材后才能在完整应用中生成，不是可直接运行的 CLI 任务。' : '导出参数可用于完整应用的 CLI；更换素材来源后，生成结果不会与参考片一致。';
  $('summary').textContent = `${{'9:16':'竖屏','16:9':'横屏','1:1':'方形'}[ratio]} ${ratio} · ${$('voice').selectedOptions[0].textContent.split(' · ')[0]}配音 · ${p.subtitle_enabled?'开启':'关闭'}字幕`;
}
form.addEventListener('input', () => { formDirty = true; render(); });
form.addEventListener('change', () => { formDirty = true; render(); });
window.addEventListener('resize', render);
$('load-example').addEventListener('click', () => {
  if ((formDirty || $('subject').value.trim() || $('script').value.trim()) && !window.confirm('载入洛阳示例会替换当前文案与全部创作参数，继续吗？')) return;
  const p = example.params;
  form.reset();
  clearImage();
  const mapping = {subject:'video_subject',script:'video_script',language:'video_language',source:'video_source',fit:'video_fit_mode',duration:'video_clip_duration',concat:'video_concat_mode',transition:'video_transition_mode',voice:'voice_name',rate:'voice_rate',music:'bgm_type',position:'subtitle_position','font-size':'font_size','text-color':'text_fore_color','stroke-color':'stroke_color',requirements:'video_script_prompt'};
  Object.entries(mapping).forEach(([id,key]) => { $(id).value = p[key]; });
  form.elements.aspect.value = p.video_aspect;
  $('terms').value = p.video_terms.join(', ');
  $('music-volume').value = Math.round(p.bgm_volume * 100);
  $('subtitle-enabled').checked = p.subtitle_enabled;
  $('subtitle-background').checked = Boolean(p.text_background_color);
  exampleLoaded = true; formDirty = false;
  chooseTab($('visuals-tab'));
  $('reference-example').hidden = false;
  $('audio-help').textContent = '原始声源与配乐未知。云希 / 1.0×仅作重新配音起点；未选随机音乐，15%为日后混音建议。原片播放器保留原声，不受这些参数影响。';
  $('subtitle-help').textContent = '参考字幕约30px@720p；此处45px按1080p输出折算，字体为近似选择。片中标题、地图标注须单独制作；下方可试排新字幕。';
  $('feedback').textContent = '已载入洛阳示例：原片、整理文案、横屏参数与13段分镜。未调用 AI 生成服务。';
  render();
  const video = $('reference-video');
  if (!video.getAttribute('src')) video.src = 'examples/luoyang/reference.mp4';
  else video.currentTime = 0;
  $('reference-status').textContent = '正在载入参考片…';
  video.play().then(() => { $('reference-status').textContent = '原片播放中，可用播放器调节音量。'; }).catch(() => { $('reference-status').textContent = '参考片已载入，点击播放器播放键即可观看。'; });
  $('reference-example').scrollIntoView({behavior:'instant',block:'start'});
});
$('edit-example').addEventListener('click', () => {
  $('reference-video').pause();
  $('editor').scrollIntoView({behavior:'instant',block:'start'});
  $('subject').focus({preventScroll:true});
});
$('reference-video').addEventListener('pause', () => { if (!$('reference-video').ended) $('reference-status').textContent = '参考片已暂停，可在播放器中继续观看。'; });
$('reference-video').addEventListener('playing', () => { $('reference-status').textContent = '原片播放中，可用播放器调节音量。'; });
$('reference-video').addEventListener('error', () => { $('reference-status').textContent = '视频暂时未能加载，可通过「下载参考片」打开；文案和分镜仍可使用。'; });
$('reference-video').addEventListener('ended', () => { $('reference-status').textContent = '参考片播放完毕，可重播或继续调整文案与参数。'; });
example.shots.forEach(shot => {
  const li = document.createElement('li'), title = document.createElement('strong'), detail = document.createElement('p'), prompt = document.createElement('p');
  title.textContent = `${shot.start}–${Number(shot.end.toFixed(2))} 秒 · ${shot.title}`;
  detail.textContent = shot.visual; prompt.textContent = `画面提示：${shot.prompt}`;
  li.append(title,detail,prompt); $('example-shots').append(li);
});
example.notes.forEach(note => { const li = document.createElement('li'); li.textContent = note; $('example-notes').append(li); });
let imageUrl;
$('preview-image').addEventListener('change', () => {
  const file = $('preview-image').files[0];
  if (!file) return;
  if (!file.type.startsWith('image/') || file.size > 20 * 1024 * 1024) { $('feedback').textContent = '请选择不超过 20 MB 的图片。'; $('preview-image').value=''; return; }
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  imageUrl = URL.createObjectURL(file); $('preview-photo').src = imageUrl;
  $('preview-photo').hidden = false; $('preview-empty').hidden = true; $('remove-image').hidden = false;
});
function clearImage() {
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  imageUrl = undefined; $('preview-photo').removeAttribute('src'); $('preview-photo').hidden = true;
  $('preview-empty').hidden = false; $('remove-image').hidden = true; $('preview-image').value='';
}
$('remove-image').addEventListener('click', clearImage);
form.addEventListener('submit', e => {
  e.preventDefault(); const data = params();
  if (!data.video_subject && !data.video_script) { $('feedback').textContent='请先填写主题或文案，再导出创作方案。'; $('subject').focus(); return; }
  const isLocal = data.video_source === 'local';
  const output = isLocal ? {
    format:'good-flow-storyboard-plan-v1', executable_cli_task:false,
    instruction:'制作方案，不可直接交给 --batch-file。请先准备分镜素材，在完整应用选择本地文件并配置配音服务。参考原片不可视作无字幕背景素材。',
    suggested_params:data,
    reference:exampleLoaded ? {title:example.title,source_facts:example.source_facts,closing_text:example.closing_text,notes:example.notes,shots:example.shots,storyboard_note:'分镜来自参考片；若文案已修改，请相应调整分镜与时长。'} : null
  } : [data];
  const blob = new Blob([JSON.stringify(output, null, 2)], {type:'application/json'});
  const url=URL.createObjectURL(blob), link=document.createElement('a');
  link.href=url; link.download=isLocal?'good-flow-storyboard.json':'good-flow-tasks.json'; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('feedback').textContent = isLocal ? '分镜方案已导出，包含文案、推定参数与参考分镜。请准备本地素材后在完整应用配置生成；此文件不是 CLI 任务。' : '创作方案已导出。可在完整应用中通过 CLI 的 --batch-file 参数使用；预览图片不包含在方案内。';
});
render();
