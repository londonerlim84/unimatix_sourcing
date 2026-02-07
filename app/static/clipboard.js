/**
 * 테이블 데이터를 TSV(탭 구분) 형식으로 클립보드에 복사.
 * 구글 시트에 바로 붙여넣기 가능.
 */
function copyTableTSV() {
    const table = document.getElementById('result-table');
    if (!table) return;

    const rows = table.querySelectorAll('tr');
    const lines = [];

    rows.forEach(row => {
        const cells = row.querySelectorAll('th, td');
        const values = [];
        cells.forEach(cell => {
            values.push(cell.textContent.trim());
        });
        lines.push(values.join('\t'));
    });

    const tsv = lines.join('\n');

    navigator.clipboard.writeText(tsv).then(() => {
        showToast('클립보드에 복사되었습니다! 구글시트에 붙여넣기(Ctrl+V) 하세요.');
    }).catch(() => {
        // Fallback for older browsers
        const textarea = document.createElement('textarea');
        textarea.value = tsv;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand('copy');
        document.body.removeChild(textarea);
        showToast('클립보드에 복사되었습니다!');
    });
}

function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.style.display = 'block';
    setTimeout(() => {
        toast.style.display = 'none';
    }, 3000);
}
