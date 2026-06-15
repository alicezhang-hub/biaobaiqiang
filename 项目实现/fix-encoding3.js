const fs = require('fs');

const filePath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html';
const content = fs.readFileSync(filePath, 'utf8');
const lines = content.split('\n');

const line1656 = lines[1655];

// Use the actual characters from the file
const targetChars = line1656.substring(11); // Get characters after "// "
console.log('Target chars:', targetChars);
console.log('Length:', targetChars.length);

// Replace using the actual characters
if (line1656.includes(targetChars)) {
    console.log('✅ Found the characters!');
    const newLine = line1656.replace(targetChars, '页面加载');
    lines[1655] = newLine;

    const fixedContent = lines.join('\n');
    fs.writeFileSync(filePath, fixedContent, 'utf8');
    console.log('✅ File fixed!');

    // Verify
    const verifyContent = fs.readFileSync(filePath, 'utf8');
    const verifyLines = verifyContent.split('\n');
    console.log('\nFixed line 1656:', verifyLines[1655]);
} else {
    console.log('❌ Still cannot find');
}
