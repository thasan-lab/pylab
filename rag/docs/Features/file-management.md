# File Management API

## Feature Overview

Handles file uploads and retrieval for user profile pictures and other attachments (e.g. leave documents, report templates, fund-related documents). Uploaded files are first staged to a temporary directory; callers are responsible for moving or copying them to their final destination by invoking the appropriate service methods. A separate endpoint returns the per-file-type validation rules so clients can pre-validate before uploading.

**Base path:** `/api/File`  
**Access control:** All endpoints require a valid JWT bearer token.  
**Role:** Admin | HR | Team | User | EM

---

## Data Model

### Upload request — multipart/form-data fields

| Field | Type | Required | Description |
|---|---|---|---|
| `FormFile` | `file` | Yes | The binary file to upload. |
| `FileType` | `string` | Yes | Logical file type key used to select the validation criteria. See supported values in the Business Rules section. |

### FileValidationCriteria response fields

| Field | Type | Required | Description |
|---|---|---|---|
| `fileType` | `string` | — | The logical type key this criteria applies to. |
| `maxSizeInBytes` | `integer \| null` | — | Maximum permitted file size in bytes. `null` if no size limit is enforced for this type. |
| `allowedExtensions` | `string[]` | — | List of permitted file extensions including the leading dot (e.g. `".jpg"`). |
| `allowedImageDimension` | `object \| null` | — | Pixel dimension constraints. Present only for image types that enforce dimensions; `null` otherwise. |
| `allowedImageDimension.minWidth` | `integer` | — | Minimum image width in pixels. |
| `allowedImageDimension.maxWidth` | `integer` | — | Maximum image width in pixels. |
| `allowedImageDimension.minHeight` | `integer` | — | Minimum image height in pixels. |
| `allowedImageDimension.maxHeight` | `integer` | — | Maximum image height in pixels. |
| `allowedImageDimension.shouldSquareShaped` | `boolean` | — | When `true`, the image width and height must be equal (square). |

---

## Business Rules

| Rule | Details |
|---|---|
| `FileType` must be a known key | The `FileType` field in the upload request must match one of the registered type keys. An unknown or missing value returns `400 Bad Request` with the message `"Invalid File Type"`. |
| Supported file types | `ProfilePicture`, `LeaveDocuments`, `LeaveReportTemplate`, `SkillDevFundCertificationInvoiceDocument`, `SkillDevFundCertificationDocument`, `TeamEngagementFundInvoiceDocument`, `TeamEngagementFundImageDocument`. |
| Max file size (where applicable) | Most types cap at 2 MB (2,097,152 bytes). `LeaveReportTemplate` has no size limit. |
| `ProfilePicture` extensions | `.jpg`, `.jpeg`, `.png` |
| `LeaveDocuments` extensions | `.jpg`, `.jpeg`, `.png`, `.pdf`, `.zip` |
| `LeaveReportTemplate` extensions | `.xlsx` |
| `SkillDevFundCertificationInvoiceDocument` extensions | `.jpg`, `.jpeg`, `.png`, `.pdf` |
| `SkillDevFundCertificationDocument` extensions | `.jpg`, `.jpeg`, `.png`, `.pdf` |
| `TeamEngagementFundInvoiceDocument` extensions | `.jpg`, `.jpeg`, `.png`, `.pdf`, `.zip` |
| `TeamEngagementFundImageDocument` extensions | `.jpg`, `.jpeg`, `.png` |
| `ProfilePicture` dimension constraints | Width and height must each be between 340 px and 1024 px. The image must be square (width == height). |
| Temporary staging | Successfully uploaded files are written to `App_Data/TemporaryUploads/` with a random prefix prepended to the original filename (`<randomPrefix>_<originalName>`). Callers must subsequently move or copy the file to its permanent location. |
| Automatic temp-file cleanup | After each upload, files older than 4 hours are deleted from the temporary directory. |
| Profile picture lookup is case-insensitive | `GET /api/File/{fileName}` and `GET /api/File/profile-picture` perform a case-insensitive filename match against the `Media/avatars/` directory on both Windows and Linux. |
| Missing profile picture returns 400 | If no matching file is found in `Media/avatars/`, a `400 Bad Request` is returned rather than `404`. |
| Upload response is a filename string | `POST /api/File` returns the generated temporary filename (a plain string), not a JSON object. |

---

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/File` | Upload a file to the temporary staging area and receive its generated filename. |
| `GET` | `/api/File/{fileName}` | Retrieve a profile picture from `Media/avatars/` as a Base64-encoded stream. |
| `GET` | `/api/File/profile-picture` | Retrieve a profile picture from `Media/avatars/` as raw bytes (inline download). |
| `GET` | `/api/File/ValidationCriteria/{fileType}` | Return the validation constraints for the given file type. |

---

### POST /api/File

Uploads a file to the temporary staging area. The file is validated against the rules for the specified `FileType`, then saved with a random prefix in the filename. Returns the generated temporary filename, which must be provided to subsequent operations that move the file to its permanent location.

#### Request

```http
POST /api/File
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

| Form field | Description |
|---|---|
| `FormFile` | The binary file to upload. |
| `FileType` | Logical type key (e.g. `ProfilePicture`, `LeaveDocuments`). Controls which validation rules apply. |

#### Success Response — 200 OK

Returns the generated temporary filename as a plain string (not JSON).

```
abc123xyz.tmp_photo.jpg
```

The value is the name under which the file was saved in `App_Data/TemporaryUploads/`. Pass it to the move/copy service methods to promote the file to its final location.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | `FileType` is missing, unrecognised, or `null`. |
| `400 Bad Request` | File size exceeds the `MaxSizeInBytes` limit for the given type. |
| `400 Bad Request` | File extension is not in the allowed list for the given type. |
| `400 Bad Request` | Image dimensions are outside the allowed range (applies to `ProfilePicture`). |
| `400 Bad Request` | Image is not square when `ShouldSquareShaped` is `true` (applies to `ProfilePicture`). |
| `400 Bad Request` | `FormFile` is missing (required field). |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have a permitted role. |

---

### GET /api/File/{fileName}

Retrieves a profile picture from `Media/avatars/` and returns it as a Base64-encoded stream. The filename lookup is case-insensitive.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `fileName` | `string` | Name of the file in the `Media/avatars/` directory (e.g. `abc123xyz.tmp_photo.jpg`). |

#### Request

```http
GET /api/File/abc123xyz.tmp_photo.jpg
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the file content as a Base64-encoded byte stream. The `Content-Type` header is set to `image/<extension>` (e.g. `image/jpg`). No filename is suggested for download.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No file matching `fileName` exists in `Media/avatars/`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have a permitted role. |

---

### GET /api/File/profile-picture

Retrieves a profile picture from `Media/avatars/` and returns it as raw image bytes with an inline-download content disposition. The filename lookup is case-insensitive.

#### Query Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `fileName` | `string` | Yes | Name of the file in the `Media/avatars/` directory. |

#### Request

```http
GET /api/File/profile-picture?fileName=abc123xyz.tmp_photo.jpg
Authorization: Bearer <token>
```

#### Success Response — 200 OK

Returns the raw image bytes. The `Content-Type` header is set to `image/<extension>` (e.g. `image/jpeg`). The original `fileName` is suggested as the download name via `Content-Disposition`.

#### Error Responses

| Status | Condition |
|---|---|
| `400 Bad Request` | No file matching `fileName` exists in `Media/avatars/`. |
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have a permitted role. |

---

### GET /api/File/ValidationCriteria/{fileType}

Returns the validation constraints for the specified file type. Clients use this to perform pre-upload validation in the UI before sending the file to `POST /api/File`.

#### Path Parameters

| Parameter | Type | Description |
|---|---|---|
| `fileType` | `string` | The logical file type key (e.g. `ProfilePicture`, `LeaveDocuments`). Case-sensitive. |

#### Request

```http
GET /api/File/ValidationCriteria/ProfilePicture
Authorization: Bearer <token>
```

#### Success Response — 200 OK

```jsonc
{
  "fileType": "ProfilePicture",          // the logical type key this criteria applies to
  "maxSizeInBytes": 2097152,             // maximum allowed file size in bytes (2 MB); null if no limit
  "allowedExtensions": [                 // list of accepted file extensions (with leading dot)
    ".jpg",
    ".jpeg",
    ".png"
  ],
  "allowedImageDimension": {             // pixel dimension constraints; null if type is not an image or has no dimension rules
    "minWidth": 340,                     // minimum image width in pixels
    "maxWidth": 1024,                    // maximum image width in pixels
    "minHeight": 340,                    // minimum image height in pixels
    "maxHeight": 1024,                   // maximum image height in pixels
    "shouldSquareShaped": true           // true = width must equal height (square images only)
  }
}
```

For a type without dimension constraints (e.g. `LeaveDocuments`), the response looks like:

```jsonc
{
  "fileType": "LeaveDocuments",          // the logical type key this criteria applies to
  "maxSizeInBytes": 2097152,             // maximum allowed file size in bytes (2 MB)
  "allowedExtensions": [                 // list of accepted file extensions
    ".jpg",
    ".jpeg",
    ".png",
    ".pdf",
    ".zip"
  ],
  "allowedImageDimension": null          // null — no dimension constraints for this type
}
```

#### Error Responses

| Status | Condition |
|---|---|
| `401 Unauthorized` | No valid JWT token provided. |
| `403 Forbidden` | Authenticated user does not have a permitted role. |

Note: if `fileType` is unrecognised, the service returns `null` and ASP.NET Core serialises this as a `204 No Content` response (no error body).

---

## Error Response Shape

All `400`-class error responses follow the RFC 7807 Problem Details format:

```jsonc
{
  "status": 400,                                                           // mirrors the HTTP status code
  "title": "Uploaded file's size can not be greater than 2 MB.",          // human-readable error message
  "instance": "/api/File",                                                 // request path where the error occurred
  "detail": "..."                                                          // stack trace; only present in development environments
}
```

| Field | Type | Description |
|---|---|---|
| `status` | `integer` | HTTP status code. |
| `title` | `string` | Human-readable error message. |
| `instance` | `string` | The request path where the error occurred. |
| `detail` | `string` | Stack trace — only present in development environments. |

---

## Test Scenarios

| Scenario | Input | Expected Outcome |
|---|---|---|
| Upload a valid profile picture | `POST /api/File` with a 500×500 px `.jpg`, size < 2 MB, `FileType: ProfilePicture` | `200 OK` — returns the generated temporary filename string |
| Upload exceeds max size | `POST /api/File` with a 3 MB `.jpg`, `FileType: ProfilePicture` | `400 Bad Request` — message states the 2 MB limit |
| Upload with disallowed extension | `POST /api/File` with a `.gif` file, `FileType: ProfilePicture` | `400 Bad Request` — message lists allowed extensions |
| Upload non-square profile picture | `POST /api/File` with a 400×600 px `.jpg`, `FileType: ProfilePicture` | `400 Bad Request` — image must be square |
| Upload profile picture outside dimension range | `POST /api/File` with a 200×200 px `.jpg`, `FileType: ProfilePicture` | `400 Bad Request` — width/height below minimum 340 px |
| Upload with unknown file type | `POST /api/File` with `FileType: Unknown` | `400 Bad Request` — `"Invalid File Type"` |
| Upload with missing FileType | `POST /api/File` with `FileType` field omitted | `400 Bad Request` — `"Invalid File Type"` |
| Upload FormFile missing | `POST /api/File` with no file attached | `400 Bad Request` — `FormFile` is required |
| Upload a valid leave document | `POST /api/File` with a `.pdf`, size < 2 MB, `FileType: LeaveDocuments` | `200 OK` — returns the generated temporary filename string |
| Upload a valid XLSX report template | `POST /api/File` with a `.xlsx`, `FileType: LeaveReportTemplate` | `200 OK` — no size limit enforced for this type |
| Get profile picture that exists | `GET /api/File/photo.jpg`, file `photo.jpg` exists in `Media/avatars/` | `200 OK` — Base64-encoded image stream with `Content-Type: image/jpg` |
| Get profile picture with different casing | `GET /api/File/PHOTO.JPG`, file `photo.jpg` exists (different case) | `200 OK` — case-insensitive match succeeds |
| Get profile picture that does not exist | `GET /api/File/nonexistent.jpg`, no matching file | `400 Bad Request` — `"There is no Profile Picture"` |
| Get profile picture via query param (exists) | `GET /api/File/profile-picture?fileName=photo.jpg`, file exists | `200 OK` — raw image bytes, filename in `Content-Disposition` |
| Get profile picture via query param (missing) | `GET /api/File/profile-picture?fileName=nonexistent.jpg` | `400 Bad Request` — `"There is no Profile Picture"` |
| Get validation criteria for known type | `GET /api/File/ValidationCriteria/ProfilePicture` | `200 OK` — criteria object with extensions, max size, and dimension rules |
| Get validation criteria for type without dimensions | `GET /api/File/ValidationCriteria/LeaveDocuments` | `200 OK` — criteria object with `allowedImageDimension: null` |
| Get validation criteria for type without size limit | `GET /api/File/ValidationCriteria/LeaveReportTemplate` | `200 OK` — criteria object with `maxSizeInBytes: null` |
| Get validation criteria for unknown type | `GET /api/File/ValidationCriteria/UnknownType` | `204 No Content` — service returns `null`, no error body |
| Unauthenticated request | Any request without a JWT token | `401 Unauthorized` |
| Insufficient role | Request with a valid JWT but a role outside Admin / HR / Team / User / EM | `403 Forbidden` |
