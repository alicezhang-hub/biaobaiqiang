const fs = require('fs');

const filePath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html';
const buf = fs.readFileSync(filePath);
const content = buf.toString('utf8');

// Find all control characters (except newline, tab, carriage return)
const controlChars = [];
for (let i = 0; i < content.length; i++) {
    const code = content.charCodeAt(i);
    if ((code < 32 && code !== 10 && code !== 13 && code !== 9) || code === 127) {
        const lineNum = content.substring(0, i).split('\n').length;
        controlChars.push({
            position: i,
            line: lineNum,
            charCode: code,
            char: content[i],
            context: JSON.stringify(content.substring(Math.max(0, i - 20), i + 20))
        });
    }
}

if (controlChars.length > 0) {
    console.log(`❌ Found ${controlChars.length} control character(s):`);
    controlChars.forEach((c, idx) => {
        console.log(`\n${idx + 1}. Line ${c.line}, Position ${c.position}: U+${c.charCode.toString(16).toUpperCase()}`);
        console.log(`   Context: ${c.context}`);
    });
} else {
    console.log('✅ No control characters found');

    // Try a different approach: extract script and test with acorn or just find the error
    const scriptMatch = content.match(/<script>([\s\S]*)<\/script>/);
    if (scriptMatch) {
        const scriptContent = scriptMatch[1];

        // Write to temp file and try to parse with node
        const tempPath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/temp-test.js';
        fs.writeFileSync(tempPath, scriptContent, 'utf8');

        console.log('\n✅ Script extracted to temp file');
        console.log('Script length:', scriptContent.length, 'characters');
        console.log('Lines:', scriptContent.split('\n').length);
    }
}
