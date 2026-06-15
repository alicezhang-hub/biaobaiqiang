const fs = require('fs');

const filePath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html';
const content = fs.readFileSync(filePath, 'utf8');
const lines = content.split('\n');

const line1656 = lines[1655];
console.log('Line 1656:', line1656);
console.log('\nCharacter analysis:');

for (let i = 0; i < line1656.length; i++) {
    const char = line1656[i];
    const code = char.charCodeAt(0);
    console.log(`  Position ${i}: "${char}" (U+${code.toString(16).toUpperCase()}, decimal: ${code})`);
}

// Try to find the exact bytes
const commentPart = line1656.trim().substring(2); // Remove "//"
console.log('\nComment part bytes:');
const buffer = Buffer.from(commentPart);
console.log(Array.from(buffer).map(b => b.toString(16).padStart(2, '0')).join(' '));
