#!/usr/bin/env node
/**
 * decrypt_cc_ts.js - 使用 CC 官方 hls.js 自带的 AES 类解密 TS 分片。
 *
 * 用法: cat encrypted.ts | node decrypt_cc_ts.js <keyUrl> [ivHex] [hlsJsUrl]
 *
 * 参数:
 *   keyUrl     - CC hlskey 地址
 *   ivHex      - 16 进制 IV（可选，默认全零）
 *   hlsJsUrl   - CC hls.js CDN 地址（可选，默认 https://p.bokecc.com/js/player/hls.js?v=3）
 *                每次运行时实时从 CDN 拉取最新版，确保与 CC 服务端同步
 *
 * stdin:  加密的 TS 分片二进制数据
 * stdout: 解密后的干净 TS 二进制数据
 * stderr: 日志/错误信息
 */

const fs = require('fs');

// CC hls.js 默认 CDN 地址（每次实时拉取，确保与 CC 服务端同步）
const CC_HLS_CDN_URL = 'https://p.bokecc.com/js/player/hls.js?v=3';

function main() {
    const keyUrl = process.argv[2];
    const ivHex = process.argv[3] || '';
    const hlsJsUrl = process.argv[4] || CC_HLS_CDN_URL;

    if (!keyUrl) {
        process.stderr.write('Usage: cat encrypted.ts | node decrypt_cc_ts.js <keyUrl> [ivHex] [hlsJsUrl]\n');
        process.exit(1);
    }

    // 1. 实时从 CDN 拉取最新 hls.js（CC 会动态更新，不能写死）
    process.stderr.write('[decrypt_cc_ts] 正在拉取最新 CC hls.js...\n');
    const hlsCode = fetchSync(hlsJsUrl, 30000);
    if (!hlsCode || hlsCode.length === 0) {
        process.stderr.write('ERROR: 无法从 CDN 获取 hls.js\n');
        process.exit(1);
    }
    const hlsCodeStr = hlsCode.toString('utf8');
    process.stderr.write('[decrypt_cc_ts] hls.js 拉取完成 (' + hlsCodeStr.length + ' bytes)\n');

    // 2. 从 hls.js 源码中提取 AES 类
    const AesClass = extractAesClass(hlsCodeStr);
    if (!AesClass) {
        process.stderr.write('ERROR: 无法从 hls.js 中提取 AES 类\n');
        process.exit(1);
    }

    // 3. 获取密钥
    const keyBuf = fetchSync(keyUrl, 15000);
    if (!keyBuf) {
        process.stderr.write('ERROR: 无法获取密钥\n');
        process.exit(1);
    }

    // CC hlskey 返回 32 字节，AES 使用前 16 字节
    const aesKey = keyBuf.slice(0, 16);

    // 4. 从 stdin 读取加密 TS
    const stdinBuf = fs.readFileSync(process.stdin.fd);
    if (stdinBuf.length === 0) {
        process.stderr.write('ERROR: stdin 没有数据\n');
        process.exit(1);
    }

    // 5. 用 CC AES 类解密
    try {
        const cleanTs = decryptWithAesClass(AesClass, stdinBuf, aesKey, ivHex);
        process.stdout.write(cleanTs);
    } catch (e) {
        process.stderr.write('ERROR: 解密失败: ' + e.message + '\n');
        process.exit(1);
    }
}

/**
 * 从 CC hls.js 源码中提取 AES 构造函数和原型方法。
 * 返回 { constructor, prototypeKeys } 或直接返回一个可调用的工厂。
 */
function extractAesClass(code) {
    // 找 uint8ArrayToUint32Array_ 定位 AES 类代码块
    const marker = 'uint8ArrayToUint32Array_';
    const idx = code.indexOf(marker);
    if (idx < 0) return null;

    // 往回找构造函数开始: 模式是 "}var e=t.prototype;return"
    // 往前找: 找到最近的一个 "function" 或者类的开始
    const beforeReturn = code.lastIndexOf('return', idx);
    // 再往前找 where the prototype object 't' is created
    // Pattern: this.initTable()}var e=t.prototype;
    const constrEnd = code.lastIndexOf('}var e=', idx);
    if (constrEnd < 0) return null;

    // 往回找到构造函数开始的 "function"
    // 从 constrEnd 往回找，第一个 "function(" 或 ",function("
    let funcStart = code.lastIndexOf('function(', constrEnd);
    if (funcStart < 0) return null;

    // 检查前面的字符是不是合法的函数参数结束
    // 常见模式: ...,function(t){...this.initTable()}var e=t.prototype;return e.xxx=...
    // 或者: aes=function(t){...}
    let beforeFunc = code.substring(Math.max(0, funcStart - 1), funcStart);
    if (beforeFunc === ',' || beforeFunc === '=' || beforeFunc === '(') {
        // Good, it's a function expression
    } else if (beforeFunc === ' ') {
        // May be preceded by something, try to find the complete expression
        let prevComma = code.lastIndexOf(',', funcStart - 1);
        if (prevComma > funcStart - 50) {
            let prevEq = code.lastIndexOf('=', funcStart - 1);
            if (prevEq > prevComma) funcStart = prevEq + 1;
        }
    }

    // 找到函数体的结束: 匹配 {}
    // 从 constrEnd 往后找到 decrypt 方法结束
    const decryptIdx = code.indexOf('.decrypt=', constrEnd);
    if (decryptIdx < 0) return null;

    // 找到 decrypt 函数的结束: 它是最后一个方法
    // 之后应该是 "}}}" 或者 "}" 的嵌套
    let depth = 0;
    let startFound = false;
    let endIdx = decryptIdx;

    for (let i = decryptIdx; i < code.length; i++) {
        const ch = code[i];
        if (ch === '{') {
            depth++;
            startFound = true;
        } else if (ch === '}') {
            depth--;
            if (startFound && depth <= 1) {
                // decrypt 函数体结束，再往后找外层 }
                // 外层 = prototype + return 的 {}
                endIdx = i + 1;
                // 再往外一层（AES 工厂函数体）
                let remaining = code.substring(endIdx);
                let extraDepth = 0;
                for (let j = 0; j < remaining.length; j++) {
                    if (remaining[j] === '{') extraDepth++;
                    else if (remaining[j] === '}') {
                        extraDepth--;
                        if (extraDepth < 0) {
                            endIdx = endIdx + j + 1;
                            break;
                        }
                    }
                }
                break;
            }
        }
    }

    if (endIdx <= funcStart + 10) return null;

    // 提取完整的 AES 工厂函数代码
    let aesCode = code.substring(funcStart, endIdx);

    // 补齐前面的部分：找到完整的函数表达式
    // 处理 .aes=function(x,y){...} 之类的前缀
    // 尝试找到函数名或者赋值目标
    // 如果 aesCode 以 function( 开头，它可能是一个 IIFE 的一部分
    // 检查前面是否有变量赋值
    let beforeAes = code.substring(Math.max(0, funcStart - 30), funcStart);
    // 检查是否是 .xxx=function 的模式
    if (beforeAes.includes('.') || beforeAes.includes('=')) {
        let eqPos = beforeAes.lastIndexOf('=');
        if (eqPos >= 0) {
            // 获取赋值左边的变量名
            let leftSide = beforeAes.substring(eqPos + 1).replace(/[,\s]/g, '');
            // 如果是 .xxx 形式的赋值，补全变量名
        }
    }

    // 包装为可执行函数
    // 在 Node.js vm 中执行
    try {
        const vm = require('vm');
        const sandbox = { result: null, Uint32Array, DataView, Uint8Array, ArrayBuffer };
        // aesCode 是 function(t){...} 这种表达式
        // 我们需要把它变成 result = function(t){...} 来捕获
        const scriptCode = 'result = (' + aesCode + ');';
        vm.runInNewContext(scriptCode, sandbox, { timeout: 1000 });
        if (typeof sandbox.result !== 'function') {
            process.stderr.write('WARN: AES 工厂不是函数\n');
            return null;
        }
        return sandbox.result;
    } catch (e) {
        process.stderr.write('AES 提取错误: ' + e.message + '\n');
        return null;
    }
}

/**
 * 使用 CC AES 类解密 TS。
 */
function decryptWithAesClass(aesFactory, encryptedBuf, keyBuf, ivHex) {
    // 创建 AES 实例
    const aes = new aesFactory(aesFactory);
    // 或者: const aes = new (aesFactory())();
    // 尝试两种方式
    if (typeof aes.expandKey !== 'function') {
        // 可能 aesFactory 本身是构造函数
        const aes2 = new (aesFactory)();
        if (typeof aes2.expandKey === 'function') {
            return _doDecrypt(aes2, encryptedBuf, keyBuf, ivHex);
        }
        // 或者工厂返回一个对象
        const obj = aesFactory();
        if (obj && obj.expandKey) {
            return _doDecrypt(obj, encryptedBuf, keyBuf, ivHex);
        }
        throw new Error('无法创建 AES 实例');
    }
    return _doDecrypt(aes, encryptedBuf, keyBuf, ivHex);
}

function _doDecrypt(aes, encryptedBuf, keyBuf, ivHex) {
    // 设置密钥
    aes.expandKey(keyBuf.buffer);

    // 准备 IV
    let iv;
    if (ivHex) {
        const ivBytes = new Uint8Array(16);
        for (let i = 0; i < 16; i++) {
            ivBytes[i] = parseInt(ivHex.substring(i * 2, i * 2 + 2), 16);
        }
        iv = ivBytes.buffer;
    } else {
        iv = new ArrayBuffer(16); // 全零
    }

    // 逐块解密 (每块 16 字节, CBC 模式)
    const blockSize = 16;
    const chunkSize = blockSize * 128; // 每批 2KB
    const resultChunks = [];

    for (let offset = 0; offset < encryptedBuf.length; offset += chunkSize) {
        const end = Math.min(offset + chunkSize, encryptedBuf.length);
        const chunk = encryptedBuf.slice(offset, end);
        const result = new Uint8Array(chunk.length);

        for (let i = 0; i < chunk.length; i += blockSize) {
            const block = new Uint8Array(chunk.buffer, chunk.byteOffset + i, blockSize);
            aes.decrypt(block.buffer, 0, iv);
            // decrypt 修改了传入的 block 的 buffer 或 iv
            // 读取解密后的数据
            result.set(new Uint8Array(block.buffer, 0, blockSize), i);
            // 更新 IV（CBC：下一个块的 IV 是当前块的加密前数据）
            iv = block.buffer.slice(0);
        }

        resultChunks.push(result);
    }

    // 合并所有块
    const totalLen = resultChunks.reduce((s, c) => s + c.length, 0);
    const final = new Uint8Array(totalLen);
    let pos = 0;
    for (const chunk of resultChunks) {
        final.set(chunk, pos);
        pos += chunk.length;
    }

    return Buffer.from(final.buffer);
}

/** 简单的同步 HTTP GET */
function fetchSync(url, timeout) {
    const urlObj = require('url').parse(url);
    const mod = urlObj.protocol === 'https:' ? require('https') : require('http');
    const chunks = [];
    let done = false;

    const req = mod.get(url, {
        headers: { 'User-Agent': 'Mozilla/5.0', 'Referer': 'https://p.bokecc.com/' },
        timeout: timeout,
    }, (res) => {
        res.on('data', c => chunks.push(c));
        res.on('end', () => { done = true; });
    });
    req.on('error', (e) => { process.stderr.write('fetch error: ' + e.message + '\n'); done = true; });
    req.end();

    // 同步等待（Node.js 同步模式限制）
    const start = Date.now();
    while (!done && Date.now() - start < timeout) {
        require('child_process').execSync('', { timeout: 0.01 }); // 让事件循环运行
    }
    return Buffer.concat(chunks);
}

main();
