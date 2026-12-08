/* Translate only interface text. Uploaded names and SVG contents are user artwork. */
const pencilLanguage = (() => {
  const english = {
    '铅笔线条生成器': 'Pencil Sketch SVG',
    '界面语言': 'Interface language',
    '下载 SVG': 'Download SVG',
    '图稿和预览': 'Drawing and preview',
    '示例线路': 'Example route',
    '粘贴的路径': 'Pasted path',
    '粘贴线条': 'Pasted line',
    '导入 SVG': 'Import SVG',
    '粘贴路径': 'Paste path',
    '路径数据 d': 'SVG path data (d)',
    '取消': 'Cancel',
    '应用路径': 'Use path',
    '预览版本': 'Preview mode',
    '原线稿': 'Original',
    '铅笔稿': 'Pencil',
    '缩小': 'Zoom out',
    '放大': 'Zoom in',
    '恢复适合窗口的大小': 'Fit to window',
    '当前线稿预览': 'Preview of the current drawing',
    '正在生成…': 'Rendering…',
    '重新生成': 'Try again',
    '笔触设置': 'Stroke settings',
    '恢复默认': 'Reset to defaults',
    '主色': 'Main color',
    '主色十六进制色值': 'Main color in hexadecimal',
    '线宽': 'Line width',
    '用原线宽': 'Use original',
    '线宽，SVG 本地单位': 'Line width in local SVG units',
    '笔触数量': 'Stroke count',
    '笔触汇聚度': 'Stroke convergence',
    '松散': 'Loose',
    '贴合': 'Tight',
    '急弯内收': 'Pull into sharp bends',
    '弯越急，笔丝越轻微向内侧靠拢': 'Draw the strokes slightly inward on sharper bends',
    '关闭': 'Off',
    '稍强': 'Stronger',
    '短线收锋': 'Tip sharpness',
    '圆端': 'Round',
    '尖收': 'Pointed',
    '施加笔触的路径': 'Paths to redraw',
    '清除选择': 'Deselect all',
    '全选': 'Select all',
    '更多设置': 'More settings',
    '笔迹随机种子': 'Random seed',
    '局部色': 'Custom color',
    '各自线宽': 'Varies',
    '自动': 'Auto',
    '部分线段使用相对单位或动态几何，已保留在原图中。': 'Segments with relative units or animated geometry remain in the original drawing.',
    '请先将复杂 CSS 转为 SVG 外观属性，再导入。': 'Convert complex CSS to SVG presentation attributes before importing.',
    '此图使用了复杂 CSS，请用“外观属性”方式重新导出 SVG。': 'This drawing uses complex CSS. Export it again using SVG presentation attributes.',
    '无法读取 SVG。请检查文件格式或路径语法。': 'Could not read the SVG. Check the file format or path syntax.',
    '此图使用外部 CSS，请将样式写入 SVG 后重新导入。': 'Embed the external styles in the SVG, then import it again.',
    '路径 ID 重复，请先为每条线指定不同的 ID。': 'Give each path a unique ID, then import the SVG again.',
    '请选择要施加笔触的路径。': 'Select a path to redraw.',
    '未找到具有实色描边、填充为空的路径。': 'No paths with a solid stroke and no fill were found.',
    '请填写正数线宽和非负整数随机种子。': 'Use a positive width and a nonnegative integer seed.',
    '请粘贴从 M 或 m 开始的 SVG 路径数据。': 'Paste SVG path data beginning with M or m.',
    '该路径没有可绘制的长度。': 'This path has no drawable length.',
    '请输入六位十六进制色值，例如 #4A8198。': 'Enter a six-digit hex color, such as #4A8198.',
    '无法读取示例。可导入 SVG 或粘贴路径。': 'Could not load the example. Import an SVG or paste a path.',
    '此次笔触生成失败。': 'Could not generate the pencil strokes.',
    '未能生成笔触。': 'Could not generate the pencil strokes.',
    '生成失败': 'Rendering failed.',
    '浏览器未能启动绘图引擎，请刷新后重试。': 'The drawing engine could not start. Refresh the page and try again.',
    '正在加载浏览器绘图引擎…': 'Loading the drawing engine…',
    '首次使用，正在加载浏览器绘图引擎…': 'Loading the drawing engine for first use…',
    '浏览器绘图引擎未能运行，请重试。': 'The drawing engine stopped. Please try again.',
    '绘图引擎加载超时，请检查网络后重试。': 'The drawing engine timed out. Check your connection and try again.',
    '正在生成铅笔笔触…': 'Rendering pencil strokes…',
    '已更新绘图参数。': 'Drawing settings have changed.',
    '无法读取绘图模块。': 'Could not load the drawing module.',
    '计算用时过长，可以先选择少数路径再生成。': 'Drawing timed out. Select fewer paths and try again.',
    '这次计算用时过长。可以先选择少数路径再生成。': 'Drawing timed out. Select fewer paths and try again.',
    '正在准备铅笔笔触和曲线计算…': 'Preparing the stroke and curve calculations…',
    '绘图引擎加载失败，请检查网络后重试。': 'The drawing engine could not load. Check your connection and try again.',
    '页面不存在。': 'Page not found.',
    '请从本机生成器窗口重新打开。': 'Reopen the local generator window.',
    '需要 JSON 格式的绘图参数。': 'Drawing parameters must use JSON.',
    '绘图参数格式有误。': 'Invalid drawing parameters.',
    '请导入 SVG 并选择要描绘的路径。': 'Import an SVG and select the paths to redraw.',
    '请先将 XML 实体展开为普通静态 SVG。': 'Expand XML entities into static SVG before importing.',
    '请导入 20 MB 以内的 SVG。': 'Import an SVG smaller than 20 MB.',
    '请为已选择的路径指定局部颜色。': 'Assign custom colors only to selected paths.',
    '种子应为整数。': 'The seed must be an integer.',
    '笔触数量须为 1 到 21 之间的整数。': 'Choose a stroke count between 1 and 21.',
    '急弯内收须为 0 到 1 之间的数值。': 'Bend pull must be between 0 and 1.',
    '宽度、汇聚度和收锋应当是有效数字。': 'Enter numbers for width, convergence and tip sharpness.',
  };

  // The shared Python renderer reports these diagnostics in English to CLI callers.
  const diagnostics = {
    '--color must be a six-digit hex color, such as #4A8198.': '主色须为六位十六进制色值，例如 #4A8198。',
    '--sharpness must be a finite number between 0 and 1.': '短线收锋须为 0 到 1 之间的数值。',
    '--convergence must be a finite number between 0 and 1.': '笔触汇聚度须为 0 到 1 之间的数值。',
    '--bend-pull must be a finite number between 0 and 1.': '急弯内收须为 0 到 1 之间的数值。',
    '--unit must be a positive finite number.': '单位比例须为正数。',
    '--seed must be a nonnegative integer.': '随机种子须为非负整数。',
    '--strands must be an integer from 1 to 21.': '笔触数量须为 1 到 21 之间的整数。',
    'Expected a namespaced SVG document.': '图稿须使用标准 SVG 命名空间。',
    'Use inline styles or SVG presentation attributes before applying pencil strokes.': '请先将样式转换为内联样式或 SVG 外观属性。',
    'select a visible centerline in the drawing, outside reusable definitions.': '请在图稿中选择一条可见的中心线。',
    'select an unfilled path with a visible solid stroke.': '请选择无填充、具有可见实色描边的路径。',
    'expand non-scaling or dashed strokes to ordinary centerlines first.': '请先将不缩放描边或虚线整理为普通中心线。',
    'move local clipping, masks or filters to a shared parent group first.': '请将剪切、蒙版或滤镜移到父级分组。',
    'move local opacity to a shared parent group first.': '请将不透明度移到父级分组。',
    'convert the CSS transform to an SVG transform attribute.': '请将 CSS 变换转为 SVG 的 transform 属性。',
    'convert animated geometry to a static centerline first.': '请先把动画路径转为静态中心线。',
    'supply --width in local SVG units.': '请用本地 SVG 单位指定线宽。',
    'width must be positive and finite.': '线宽须为有限正数。',
    'specify a visible numeric stroke-opacity.': '请指定大于零的描边不透明度。',
    'no nonzero-length contours.': '路径没有可绘制的长度。',
    'expected --path-color SELECTED_ID=#RRGGBB.': '请为选定路径指定六位十六进制色值。',
    'expected one matching SVG path or group.': '所选 ID 必须唯一匹配一条路径或一个分组。',
    'expand use-instances of this path before texturing.': '请先展开这条路径的引用实例。',
    'texture ID already exists. Start from the clean SVG.': '图中已有同名笔触，请从原始 SVG 生成。',
  };

  const supported = value => value === 'zh' || value === 'en';
  const preference = 'cyy-language';
  function detect() {
    const requested = new URL(location.href).searchParams.get('lang');
    if (supported(requested)) {
      try { localStorage.setItem(preference, requested); } catch {}
      return requested;
    }
    try {
      const saved = localStorage.getItem(preference);
      if (supported(saved)) return saved;
    } catch {}
    return /^zh\b/i.test(navigator.language) ? 'zh' : 'en';
  }
  let language = detect();
  const bindings = [];
  function translate(source) {
    if (language === 'zh') return source;
    if (Object.hasOwn(english, source)) return english[source];
    const strokes = /^(\d+) 道$/.exec(source);
    if (strokes) return strokes[1] + (strokes[1] === '1' ? ' stroke' : ' strokes');
    const rendered = /^已生成 · (\d+) 条路径$/.exec(source);
    if (rendered) return 'Rendered · ' + rendered[1] + (rendered[1] === '1' ? ' path' : ' paths');
    return source;
  }

  function status(message, isError) {
    if (!isError) return translate(message);
    if (message.startsWith('生成失败。')) {
      return (language === 'zh' ? '生成失败。' : 'Rendering failed. ') +
        status(message.slice('生成失败。'.length), true);
    }
    if (Object.hasOwn(english, message)) return translate(message);
    if (language === 'en') {
      // Unrecognized diagnostics from the Python parser may include a user-defined path ID.
      return message || 'Could not read the drawing. Check the path data and try again.';
    }
    if (Object.hasOwn(diagnostics, message)) return diagnostics[message];
    const detail = message.match(/^(.+): (.+)$/);
    if (detail && Object.hasOwn(diagnostics, detail[2])) return detail[1] + '：' + diagnostics[detail[2]];
    if (message.startsWith('No eligible centerlines in ')) return '这些路径没有可绘制的中心线：' + message.slice('No eligible centerlines in '.length);
    if (message.startsWith('Unsupported geometry: ')) return '暂不支持的路径几何：' + message.slice('Unsupported geometry: '.length);
    return '无法处理图稿。请检查路径数据后重试。';
  }

  function collectLabels(root) {
    // Capture only the original template before filenames, user paths and SVGs are inserted.
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const source = node.textContent;
      if (Object.hasOwn(english, source) || /^\d+ 道$/.test(source)) {
        const target = node;
        bindings.push(() => { target.textContent = translate(source); });
      }
    }
    for (const el of root.querySelectorAll('[title],[aria-label],[alt]')) {
      for (const attr of ['title', 'aria-label', 'alt']) {
        const source = el.getAttribute(attr);
        if (source && Object.hasOwn(english, source)) bindings.push(() => el.setAttribute(attr, translate(source)));
      }
    }
  }

  function apply() {
    document.documentElement.lang = language === 'zh' ? 'zh-CN' : 'en';
    document.title = translate('铅笔线条生成器');
    bindings.forEach(update => update());
    for (const link of document.querySelectorAll('[data-language]')) {
      const selected = link.dataset.language === language;
      if (selected) link.setAttribute('aria-current', 'true'); else link.removeAttribute('aria-current');
      const url = new URL(location.href);
      url.searchParams.set('lang', link.dataset.language);
      link.href = url.href;
    }
  }
  function init(onChange) {
    collectLabels(document.querySelector('main'));
    apply();
    for (const link of document.querySelectorAll('[data-language]')) {
      link.addEventListener('click', event => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        language = link.dataset.language;
        try { localStorage.setItem(preference, language); } catch {}
        history.replaceState(history.state, '', link.href);
        apply();
        onChange();
      });
    }
  }
  return {init, translate, status, get current() { return language; }};
})();
