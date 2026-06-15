const fs = require('fs');

const tempPath = 'c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/temp-test.js';
const content = fs.readFileSync(tempPath, 'utf8');
const lines = content.split('\n');

// Line 605 (0-indexed 604)
const line605 = lines[604];
console.log('Line 605:', line605);
console.log('\nCharacter-by-character analysis:');

for (let i = 0; i < line605.length; i++) {
    const char = line605[i];
    const code = char.charCodeAt(0);
    const isNormal = (code >= 32 && code <= 126) || code === 10 || code === 13 || code === 9 || code > 127;
    console.log(`  Position ${i}: "${char}" (U+${code.toString(16).toUpperCase()}, decimal: ${code}) ${isNormal ? '' : '⚠️ ABNORMAL!'}`);
}

// Check for the specific issue
console.log('\nLooking for demo_user:');
const demoIndex = line605.indexOf('demo_user');
if (demoIndex !== -1) {
    console.log(`Found at position ${demoIndex}`);
    console.log('Context:', JSON.stringify(line605.substring(demoIndex - 5, demoIndex + 15)));

    // Check the quote before and after
    const beforeQuote = line605[demoIndex - 1];
    const afterQuote = line605[demoIndex + 9]; // 'demo_user' is 9 chars
    console.log(`\nQuote before: "${beforeQuote}" (U+${beforeQuote.charCodeAt(0).toString(16).toUpperCase()})`);
    console.log(`Quote after: "${afterQuote}" (U+${afterQuote.charCodeAt(0).toString(16).toUpperCase()})`);
}
