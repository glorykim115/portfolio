// 배정 규칙 시연 (예시 데이터). 실제 규칙: 문의 ID로 신규 판단, 기록된 ID는 건너뜀,
// 새 ID만 다음 담당자에게 순서대로, 수기 접수는 보존.
(function () {
  var root = document.getElementById('demo');
  if (!root) return;
  var inboxEl = document.getElementById('inbox');
  var repsEl = document.getElementById('reps');
  var logEl = document.getElementById('log');
  var REPS = ['담당 가', '담당 나', '담당 다', '담당 라'];
  var s;

  function reset() {
    s = {
      seq: 1041,
      next: 3,
      assigned: { 1038: 0, 1039: 1, 1040: 2 },
      inbox: [
        { id: 1038, st: 'done' }, { id: 1039, st: 'done' }, { id: 1040, st: 'done' },
        { id: '수기', st: 'manual' }
      ],
      reps: [[1038], [1039], [1040], []],
      fresh: []
    };
    render();
    say('‘새 문의 들어오기’를 누른 뒤 실행해 보세요.');
  }

  function say(t) { logEl.textContent = t; }

  function render() {
    inboxEl.innerHTML = s.inbox.slice(-7).map(function (m) {
      var label = m.st === 'manual' ? '전화·메신저 수기 접수' : '문의 ' + m.id;
      var st = { done: '배정됨', manual: '보존', new: '대기', dup: '다시 수집됨' }[m.st];
      var cls = m.st === 'dup' ? 'new' : m.st;
      return '<li class="' + cls + '"><span>' + label + '</span><span class="st">' + st + '</span></li>';
    }).join('');
    repsEl.innerHTML = s.reps.map(function (list, i) {
      return '<div class="rep' + (i === s.next ? ' next' : '') + '"><div class="who">' + REPS[i] +
        '</div><ul>' + list.slice(-4).map(function (id) {
          return '<li' + (s.fresh.indexOf(id) > -1 ? ' class="fresh"' : '') + '>문의 ' + id + '</li>';
        }).join('') + '</ul></div>';
    }).join('');
  }

  function arrive() {
    var a = s.seq++, b = s.seq++;
    var again = Object.keys(s.assigned)[Object.keys(s.assigned).length - 1];
    s.inbox.push({ id: a, st: 'new' }, { id: +again, st: 'dup' }, { id: b, st: 'new' });
    s.fresh = [];
    render();
    say('문의 ' + a + ', ' + b + '가 새로 들어왔고, 이미 배정된 문의 ' + again + '가 한 번 더 수집됐습니다.');
  }

  function run() {
    var placed = [], skipped = 0;
    s.fresh = [];
    s.inbox.forEach(function (m) {
      if (m.st === 'dup') { m.st = 'done'; skipped++; return; }
      if (m.st !== 'new') return;
      if (s.assigned[m.id] !== undefined) { m.st = 'done'; skipped++; return; }
      s.assigned[m.id] = s.next;
      s.reps[s.next].push(m.id);
      s.fresh.push(m.id);
      placed.push(m.id + '→' + REPS[s.next]);
      s.next = (s.next + 1) % REPS.length;
      m.st = 'done';
    });
    render();
    if (!placed.length && !skipped) { say('새 문의가 없어 아무것도 바꾸지 않았습니다.'); return; }
    say('새 문의 ' + placed.length + '건 배정 (' + placed.join(', ') + '). 이미 배정된 문의 ' +
      skipped + '건은 건너뛰고, 수기 접수는 그대로 뒀습니다.');
  }

  root.addEventListener('click', function (e) {
    var b = e.target.closest('button[data-act]');
    if (!b) return;
    ({ arrive: arrive, run: run, reset: reset })[b.dataset.act]();
  });
  reset();
})();
