const fs = require('fs');

const filePath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html';
const content = fs.readFileSync(filePath, 'utf8');

// Find and fix the garbled comment
const fixedContent = content.replace(
    /\/\/\s*椤甸潰鍔犺浇/,
    '// 页面加载'
);

if (fixedContent !== content) {
    console.log('✅ Fixed garbled comment');
    fs.writeFileSync(filePath, fixedContent, 'utf8');
    console.log('✅ File saved');

    // Verify the fix
    const verifyContent = fs.readFileSync(filePath, 'utf8');
    const lines = verifyContent.split('\n');
    console.log('\nLine 1656 after fix:', lines[1655]);
} else {
    console.log('❌ Could not find garbled comment');

    // Try to find what's actually there
    const lines = content.split('\n');
    console.log('\nActual line 1656:', JSON.stringify(lines[1655]));
}
