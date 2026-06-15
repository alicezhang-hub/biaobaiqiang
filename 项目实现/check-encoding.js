const fs = require('fs');
const buf = fs.readFileSync('c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html');
const content = buf.toString('utf8');
const lines = content.split('\n');

// Check line 1656 (0-indexed 1655)
const line1656 = lines[1655];
console.log('Line 1656:', line1656);

const commentPart = line1656.replace(/^\s*\/\//, '');
console.log('Comment part:', commentPart);
console.log('Char codes:', Array.from(commentPart).map(c => c.charCodeAt(0) + ' (U+' + c.charCodeAt(0).toString(16).toUpperCase() + ')').join(', '));

// Check if these are valid Chinese characters
console.log('\nAre they valid Chinese?');
for (const char of commentPart) {
    const code = char.charCodeAt(0);
    const isValidChinese = (code >= 0x4E00 && code <= 0x9FFF) || (code >= 0x3400 && code <= 0x4DBF);
    console.log(`  ${char}: U+${code.toString(16).toUpperCase()} - ${isValidChinese ? 'Valid CJK' : 'NOT valid CJK'}`);
}
