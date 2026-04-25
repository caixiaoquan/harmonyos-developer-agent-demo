# 中文网页服务接口调用

## 接口描述

输入query，支持查询中文网页结果

## 接口地址

https://connect-api.cloud.huawei.com/api/aiNetworking/v1/webSearch

## 调用方式

### 请求参数

| **参数名称** | **可选** | **类型** | **参数说明**                                                 |
| :----------- | :------- | :------- | :----------------------------------------------------------- |
| query        | 必选     | String   | 查询词条                                                     |
| freshness    | 可选     | String   | 指定时间范围oneDay：一天内oneWeek：一周内oneMonth：一个月内oneYear：一年内YYYY-MM-DD..YYYY-MM-DD：自定义日期范围。从日期A（包含）至日期B（包含）区间段内发文的内容，如"2025-10-03..2025-11-03" 或“2025-05-03..2025-05-03”noLimit：不限默认值为noLimit注：自定义日期范围，如若日期超过当前日期 或 日期格式非法时，则过滤条件无效 |
| count        | 必选     | Integer  | 输入要查询的数量，取值范围是大于0小于等于50（实际返回结果可能会小于count指定的数量） |
| sites        | 可选     | String   | 指定站点查找结果(仅针对网页检索结果生效，对应响应字段为webResult，数量限制最多20个), 格式如：["www.pku.edu.cn","www.sz.gov.cn"] |
| category     | 可选     | String   | 查询分类，指定后只返回指定类型的搜索结果，多个行业使用逗号分隔。支持可选值：finance：金融medical：医疗technology：科技news：新闻 |

### 响应结果

（1）中文网页响应体参数

| **参数名称** | **可选** | **类型**      | **参数说明**                                                 |
| :----------- | :------- | :------------ | :----------------------------------------------------------- |
| code         | 必选     | Int           | 响应错误码。参见[错误码](https://developer.huawei.com/consumer/cn/doc/AppGallery-connect-References/agc-ainetworking-errorcode-0000002315935685)。 |
| msg          | 必选     | String        | 响应信息描述                                                 |
| webResult    | 必选     | List<webPage> | 网页搜索结果列表                                             |

（2）响应结果格式：

webPage：

| **参数名称** | **可选** | **类型** | **参数说明**                                                 |
| :----------- | :------- | :------- | :----------------------------------------------------------- |
| url          | 必选     | String   | 落地页url                                                    |
| title        | 必选     | String   | 标题                                                         |
| content      | 必选     | String   | 正文                                                         |
| chunk        | 必选     | String   | 摘要                                                         |
| siteName     | 可选     | String   | 站点名称                                                     |
| siteIcon     | 可选     | String   | 站点图标，数据格式为url                                      |
| rank         | 必选     | Integer  | rank排序，最小从0开始，与Box统一排序                         |
| publishTime  | 可选     | String   | 网页发布时间，如果没有值，默认是0。精确到秒时间戳，例如1501778280 |

### 接口鉴权

1.创建服务账号，生成服务账号密钥：

a.进入[联盟官网](https://developer.huawei.com/consumer/cn/)，点击 管理中心->凭证->服务账号密钥的创建凭证。

![img](https://alliance-communityfile-drcn.dbankcdn.com/FileServer/getFile/cmtyPub/011/111/111/0000000000011111111.20251107141603.27041234641052781209779040989664:50001231000000:2800:25C29C9C3D85C441AE26E7FDFC7883DC9DA795F3C70244584E84DB94232AFF14.png)

b.选择操作类型（默认即可）、名称（自定义），点击 创建并下载JSON，即可生成的服务账号密钥json文件。

![点击放大](https://alliance-communityfile-drcn.dbankcdn.com/FileServer/getFile/cmtyPub/011/111/111/0000000000011111111.20251107141603.74222104982624306693504202145547:50001231000000:2800:F7A0321A31E378742A8DEDEC20E8C63030DF52B28CE64F4E3364251998F20044.png)

详细步骤，可参见[创建开发者级凭证](https://developer.huawei.com/consumer/cn/doc/start/api-0000001062522591#section121611119201712)操作步骤。

2.生成jwt token

- 方式一：Java方式

  获取服务账号密钥json文件中关键信息：

![点击放大](https://alliance-communityfile-drcn.dbankcdn.com/FileServer/getFile/cmtyPub/011/111/111/0000000000011111111.20251107141603.43279537174877552877446786764812:50001231000000:2800:A71739DC442B5C8ADF292E45B7EFF6CEFE99CEA0A00554AFF7BB6DB988168442.png)

运行前，替换如下代码中PRIVATE_KEY, ISS, KID(分别对应密钥文件中的字段private_key, sub_account, key_id)

```java
/*
Copyright 2020. Huawei Technologies Co., Ltd. All rights reserved.
   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at
   http://www.apache.org/licenses/LICENSE-2.0
   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
 */

package com.huawei.jwtcreatedemo;
import com.alibaba.fastjson.JSONObject;
import org.apache.commons.codec.binary.Base64;
import org.bouncycastle.jce.provider.BouncyCastleProvider;
import java.nio.charset.StandardCharsets;
import java.security.InvalidKeyException;
import java.security.KeyFactory;
import java.security.NoSuchAlgorithmException;
import java.security.PrivateKey;
import java.security.Signature;
import java.security.SignatureException;
import java.security.spec.InvalidKeySpecException;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.Objects;

public class JWTGenerateDemo {
    // please replace it with the private_key in your json file
    // this is the plain text in this demo, please encrypt the private key in your code, only get the string between
    // '-----BEGIN PRIVATE KEY-----\n' and '\n-----END PRIVATE KEY-----\n'
    private static final String PRIVATE_KEY = "******";

    // please replace it with the sub_account in your json file
    private static final String ISS = "******";

    // please replace it with the key_id in your json file
    private static final String KID = "******";

    private static final String AUD = "https://oauth-login.cloud.huawei.com/oauth2/v3/token";

    private static final String ALG_PS256 = "PS256";

    private static final String DOT = ".";

    private static PrivateKey getPrivateKey(String key) throws NoSuchAlgorithmException, InvalidKeySpecException {
        PKCS8EncodedKeySpec keySpec = new PKCS8EncodedKeySpec(decodeBase64(key));
        KeyFactory keyFactory = KeyFactory.getInstance("RSA");
        return keyFactory.generatePrivate(keySpec);
    }

    private static byte[] decodeBase64(String Base64Str) {
        return Base64.decodeBase64(Base64Str.getBytes(StandardCharsets.UTF_8));
    }

    private String createJwt()
        throws NoSuchAlgorithmException, InvalidKeySpecException, InvalidKeyException, SignatureException {
        long iat = System.currentTimeMillis() / 1000;
        long exp = iat + 3600;

        // jwt header
        JSONObject header = new JSONObject();
        header.put("alg", ALG_PS256);
        header.put("kid", KID);
        header.put("typ", "JWT");

        // jwt payload
        JSONObject payload = new JSONObject();
        payload.put("aud", AUD);
        payload.put("iss", ISS);
        payload.put("exp", exp);
        payload.put("iat", iat);

        // jwt signature
        byte[] encodeHeaderBytes = Base64.encodeBase64URLSafe(header.toString().getBytes(StandardCharsets.UTF_8));
        byte[] encodePayloadBytes = Base64.encodeBase64URLSafe(payload.toString().getBytes(StandardCharsets.UTF_8));
        String encodeHeader = new String(encodeHeaderBytes, StandardCharsets.UTF_8);
        String encodePayload = new String(encodePayloadBytes, StandardCharsets.UTF_8);
        String jwtHeaderAndPayload = encodeHeader + DOT + encodePayload;
        Signature signatureInstance = Signature.getInstance("SHA256withRSA/PSS", new BouncyCastleProvider());
        signatureInstance.initSign(getPrivateKey(PRIVATE_KEY));
        signatureInstance.update(jwtHeaderAndPayload.getBytes(StandardCharsets.UTF_8));
        String signature =
            new String(Objects.requireNonNull(Base64.encodeBase64URLSafe(signatureInstance.sign())), StandardCharsets.UTF_8);

        return jwtHeaderAndPayload + DOT + signature;
    }

    public static void main(String args[])
        throws InvalidKeySpecException, NoSuchAlgorithmException, SignatureException, InvalidKeyException {
        JWTGenerateDemo JWTGenerateDemo = new JWTGenerateDemo();
        System.out.println(JWTGenerateDemo.createJwt());
    }
}
```

方式二：Python方式

读取的json文件，为上一步本章节中1(2)创建生成的服务账号密钥文件。

```python
# encoding: utf-8
import json

# Attention: 该脚本依赖以下两个package
# pip install pyjwt
# pip install cryptography

import jwt
from datetime import datetime, timedelta

with open("./xxxx.json", "r") as cf:  #读取的json文件，为上一步本章节中1(2)创建生成的服务账号密钥文件
    conf = json.load(cf)
# 密钥（务必保密！）
secret_key = conf.get("private_key", "")

payload = {
    "aud": "https://oauth-login.cloud.huawei.com/oauth2/v3/token",
    "iss": conf.get("sub_account", ""),
    "iat": datetime.utcnow(),
    "exp": datetime.utcnow() + timedelta(minutes=60)  # 过期时间（1小时后）
}

headers = {
    "alg": "PS256",
    "typ": "JWT",
    "kid": conf.get("key_id", "")
}

# 生成 JWT Token
token = jwt.encode(
    payload=payload,
    key=secret_key,
    headers=headers,
    algorithm="PS256"  # 指定签名算法
)

print(token)
```

