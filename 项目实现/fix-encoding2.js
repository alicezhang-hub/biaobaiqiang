const fs = require('fs');

const filePath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html';
const content = fs.readFileSync(filePath, 'utf8');
const lines = content.split('\n');

console.log('Before fix:');
console.log('Line 1656:', JSON.stringify(lines[1655]));

// Directly replace line 1656
if (lines[1655] && lines[1655].includes('椤甸潰鍔犺浇')) {
    lines[1655] = lines[1655].replace(/椤甸潰鍔犺浇/, '页面加载');
    console.log('\n✅ Fixed!');

    const fixedContent = lines.join('\n');
    fs.writeFileSync(filePath, fixedContent, 'utf8');

    // Verify
    const verifyContent = fs.readFileSync(filePath, 'utf8');
    const verifyLines = verifyContent.split('\n');
    console.log('After fix:');
    console.log('Line 1656:', JSON.stringify(verifyLines[1655]));
} else {
    console.log('\n❌ Pattern not found on line 1656');
}
