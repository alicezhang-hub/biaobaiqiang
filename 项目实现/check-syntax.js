const fs = require('fs');
const code = fs.readFileSync('c:/Users/Zhang/Desktop/大学/课程/零代码/biaobaiqiang/xiaoyuanbiaobaiqiang/项目实现/frontend/index.html', 'utf8');
const scriptMatch = code.match(/<script>([\s\S]*)<\/script>/);

if (scriptMatch) {
    const scriptContent = scriptMatch[1];

    // Check for unclosed template strings
    let inTemplate = false;
    let templateStart = -1;
    let inString = false;
    let stringChar = '';
    let stringStart = -1;

    for (let i = 0; i < scriptContent.length; i++) {
        const char = scriptContent[i];
        const prevChar = i > 0 ? scriptContent[i-1] : '';

        if (inTemplate) {
            if (char === '`' && prevChar !== '\\') {
                inTemplate = false;
            }
        } else if (inString) {
            if (char === stringChar && prevChar !== '\\') {
                inString = false;
            }
        } else {
            if (char === '`') {
                inTemplate = true;
                templateStart = i;
            } else if (char === "'" || char === '"') {
                inString = true;
                stringChar = char;
                stringStart = i;
            }
        }
    }

    if (inTemplate) {
        console.log('❌ Unclosed template string at position', templateStart);
        console.log('Context:', scriptContent.substring(templateStart, templateStart + 300));
    } else if (inString) {
        console.log('❌ Unclosed string at position', stringStart, 'with char:', stringChar);
        console.log('Context:', scriptContent.substring(stringStart, stringStart + 100));
    } else {
        console.log('✅ All strings properly closed');

        try {
            new Function(scriptContent);
            console.log('✅ JavaScript syntax is valid');
        } catch (e) {
            console.log('❌ Syntax error:', e.message);

            // Try to find the error location
            const lines = scriptContent.split('\n');
            for (let i = 0; i < Math.min(lines.length, 100); i++) {
                try {
                    new Function(lines.slice(0, i + 1).join('\n'));
                } catch (err) {
                    if (err.message.includes('Invalid') || err.message.includes('Unexpected') || err.message.includes('Unexpected token')) {
                        console.log('\n📍 Possible error around line', i + 1);
                        console.log('Content:', lines[i]);
                        break;
                    }
                }
            }
        }
    }
} else {
    console.log('❌ No <script> tag found');
}
