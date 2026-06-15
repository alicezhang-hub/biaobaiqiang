const fs = require('fs');
const code = fs.readFileSync('c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html', 'utf8');
const scriptMatch = code.match(/<script>([\s\S]*)<\/script>/);

if (scriptMatch) {
    const scriptContent = scriptMatch[1];

    // Look for suspicious Unicode characters
    const suspiciousChars = [];
    for (let i = 0; i < scriptContent.length; i++) {
        const charCode = scriptContent.charCodeAt(i);
        // Check for zero-width characters, BOM, soft hyphen, etc.
        if ((charCode >= 0x200B && charCode <= 0x200F) ||  // Zero-width characters
            charCode === 0xFEFF ||  // BOM
            charCode === 0x00AD ||  // Soft hyphen
            (charCode >= 0x2060 && charCode <= 0x2064) ||  // Invisible operators
            charCode === 0x180E ||  // Mongolian vowel separator
            charCode === 0x034F) {  // Combining grapheme joiner
            suspiciousChars.push({
                position: i,
                charCode: charCode,
                char: scriptContent[i],
                context: JSON.stringify(scriptContent.substring(Math.max(0, i - 20), i + 20))
            });
        }
    }

    if (suspiciousChars.length > 0) {
        console.log('❌ Found', suspiciousChars.length, 'suspicious character(s):');
        suspiciousChars.forEach((s, idx) => {
            console.log(`\n${idx + 1}. Position ${s.position}: U+${s.charCode.toString(16).toUpperCase()}`);
            console.log('   Context:', s.context);
        });
    } else {
        console.log('✅ No suspicious invisible characters found');

        // Try to find the actual error by testing smaller chunks
        console.log('\n🔍 Attempting to locate syntax error...');

        let errorFound = false;
        const lines = scriptContent.split('\n');

        // Test incrementally
        for (let endLine = 10; endLine < lines.length && !errorFound; endLine += 10) {
            try {
                new Function(lines.slice(0, endLine).join('\n'));
            } catch (e) {
                if (!errorFound && (e.message.includes('Invalid') || e.message.includes('Unexpected'))) {
                    console.log(`\n❌ Error detected around line ${endLine - 9} to ${endLine}`);
                    for (let i = Math.max(0, endLine - 15); i < endLine; i++) {
                        console.log(`${i + 1}: ${lines[i]}`);
                    }
                    errorFound = true;
                }
            }
        }

        if (!errorFound) {
            console.log('✅ Could not locate specific error line');
            console.log('\n💡 Tip: The error might be in template literals or special characters');
        }
    }
}
