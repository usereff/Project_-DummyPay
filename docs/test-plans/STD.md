# STD — תיאור בדיקות מערכת: DummyPay

המסמך כולל את כל שבע הלשוניות בגיליון המקור. כל שורת בדיקה בעלת Test ID נכללה, גם אם חלק מהשדות ריקים; מזהים שחוזרים בלשוניות שונות נשמרו בכל לשונית בנפרד.

תוכן השדות הומר מתצוגת CSV לערכי Markdown. שדות ריקים במקור מוצגים כתאים ריקים.

## [Login](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=751556303#751556303)

מקרי בדיקה מלאים/חלקיים: 2.

### LG-001 — Verify that a user with valid credentials logs in successfully

| Field | Value |
|---|---|
| Test ID | LG-001 |
| Function | test_lg_001_login_with_valid_credentials |
| Title | Verify that a user with valid credentials logs in successfully |
| Preconditions | - The user is registered<br>- The user is not logged in<br>- The user is on the Login page (https://dummypay.vercel.app/login) |
| Test Description | Verify that entering a valid email and password logs the user in and opens the Dashboard |
| Steps | 1. Open the Login page<br>2. Enter a valid email in the email field<br>3. Enter the matching password in the password field<br>4. Click the submit button |
| Test Data | Email: registered user email<br>Password: the user's correct password (taken from the .env file) |
| Expected Result | The user is logged in and the Dashboard is displayed, including the "Total balance" section |
| Type | Positive |
| Status |  |

### LG-002 — Verify that if the password is incorrect, he does not log in.

| Field | Value |
|---|---|
| Test ID | LG-002 |
| Function | test_lg_002_login_with_wrong_password_shows_error |
| Title | Verify that if the password is incorrect, he does not log in. |
| Preconditions | - The user is registered<br>- The user is not logged in<br>- The user is on the Login page (https://dummypay.vercel.app/login) |
| Test Description | Verify that entering a valid email with a wrong password shows an error message and the user stays on the Login page |
| Steps | 1. Open the Login page<br>2. Enter a valid email in the email field<br>3. Enter a wrong password in the password field<br>4. Click the submit button |
| Test Data | Email: registered user email<br>Password: WrongPassword123! |
| Expected Result | An error message is displayed, the user is not logged in, the Dashboard is not displayed and the user remains on the Login page |
| Type | Negative |
| Status |  |

## [Dashboard](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=0#0)

מקרי בדיקה מלאים/חלקיים: 3.

### ‏DB-001 — Verify that the Send Money button redirects to the Send Money page

| Field | Value |
|---|---|
| Test ID | ‏DB-001 |
| Function | test_db_001_send_money_button_redirects |
| Title | Verify that the Send Money button redirects to the Send Money page |
| Preconditions | - The user is registered and logged in to the websait<br>- The user is on the dashboard where the “Send Money” button is displayed |
| Test Description | Verify that clicking the “Send Money” button navigates the user to the Send Money page. |
| Steps | 1. Open the website "Dashboard" and log in with a valid user<br>2. Locate the “Send Money” button on the main screen<br>3. Click the “Send Money” button |
| Test Data | None |
| Expected Result | The user is redirected to the Send Money page and the page loads successfully. |
| Type | Positive |
| Status |  |

### DB-002 — Verify that the “View all” button in the "Recent transactions" component navigates to the Transaction History page

| Field | Value |
|---|---|
| Test ID | DB-002 |
| Function | test_db_002_view_all_redirects_to_transaction_history |
| Title | Verify that the “View all” button in the "Recent transactions" component navigates to the Transaction History page |
| Preconditions | - The user is registered and logged in<br>- The user is on the Dashboard page where the “Recent Transactions” component is displayed |
| Test Description | Verify that clicking “View all” in the Recent Transactions component navigates the user to the Transaction History page. |
| Steps | 1. Open the website and log in with a valid user<br>2. Locate the “Recent Transactions” component on the Dashboard<br>3. Click the “View all” button in that component |
| Test Data | None |
| Expected Result | The user is redirected to https://dummypay.vercel.app/history and the page titled “Transaction History” is displayed |
| Type | Positive |
| Status |  |

### DB-003 — Verify that the “View all” button in the “Recent notifications” component navigates to the Notifications page

| Field | Value |
|---|---|
| Test ID | DB-003 |
| Function | test_db_003_view_all_notifications_navigates |
| Title | Verify that the “View all” button in the “Recent notifications” component navigates to the Notifications page |
| Preconditions | - The user is registered and logged in<br>- The user is on the Dashboard page where the “Recent notifications” component is displayed |
| Test Description | Verify that clicking “View all” in the Recent notifications component navigates the user to the Notifications page. |
| Steps | 1. Open the website and log in with a valid user<br>2. Locate the “Recent notifications” component on the Dashboard<br>3. Click the “View all” button in that component |
| Test Data | None |
| Expected Result | The user is redirected to https://dummypay.vercel.app/notifications and the page titled “Notifications” is displayed |
| Type | Positive |
| Status |  |

## [Wallets](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=1686919585#1686919585)

מקרי בדיקה מלאים/חלקיים: 6.

### WL-001 — Verify that the converted amount equals the entered amount multiplied by the displayed rate

| Field | Value |
|---|---|
| Test ID | WL-001 |
| Function | test_wl_001_conversion_preview_equals_amount_times_rate |
| Title | Verify that the converted amount equals the entered amount multiplied by the displayed rate |
| Preconditions | - The user is registered and logged in<br>- The user is on the Wallets page<br>- The exchange rates are loaded |
| Test Description | Verify that the Conversion preview calculates the converted amount correctly according to the displayed rate |
| Steps | 1. Log in and open the Dashboard<br>2. Click “Wallets” in the sidebar<br>3. In “Conversion preview” enter an amount in the Amount field<br>4. Read the rate from the “Rate” line<br>5. Read the “Converted amount” |
| Test Data | Amount: 200 (default currencies: EUR to USD) |
| Expected Result | Converted amount = Amount × Rate, rounded to 2 decimals (for example 200 × 1.097454 = $219.49) |
| Type | Positive |
| Status |  |

### WL-002 — Verify that Total balance (approximate) equals the sum of all wallets converted to the display currency

| Field | Value |
|---|---|
| Test ID | WL-002 |
| Function | test_wl_002_total_balance_equals_sum_of_wallets |
| Title | Verify that Total balance (approximate) equals the sum of all wallets converted to the display currency |
| Preconditions | - The user is registered and logged in<br>- The user has at least one wallet<br>- The user is on the Wallets page |
| Test Description | Verify that the total balance is calculated correctly from the wallet balances and the exchange rates |
| Steps | 1. Log in and open the Dashboard<br>2. Click “Wallets” in the sidebar<br>3. Read the Available balance of each wallet<br>4. Read the exchange rates of the display currency from “Exchange rates”<br>5. Read “Total balance (approximate)” |
| Test Data | Existing balances, for example ILS 13,000.00, EUR 30.65, GBP 0.00 (display currency EUR) |
| Expected Result | Total = ILS ÷ (EUR→ILS rate) + EUR + GBP ÷ (EUR→GBP rate), with tolerance of 0.01 (for example 13,000 ÷ 3.589113 + 30.65 ≈ €3,652.71) |
| Type | Positive |
| Status |  |

### WL-003 — Verify that the Swap button reverses the From and To currencies and inverts the rate

| Field | Value |
|---|---|
| Test ID | WL-003 |
| Function | test_wl_003_swap_reverses_currencies |
| Title | Verify that the Swap button reverses the From and To currencies and inverts the rate |
| Preconditions | - The user is registered and logged in<br>- The user is on the Wallets page<br>- The exchange rates are loaded |
| Test Description | Verify that clicking Swap exchanges the source and target currencies, and the new rate is the inverse of the previous one |
| Steps | 1. Log in and open the Dashboard<br>2. Click “Wallets” in the sidebar<br>3. Note the currencies and the rate in the “Rate” line<br>4. Click “Swap”<br>5. Read the “Rate” line again |
| Test Data | None (default currencies: EUR to USD) |
| Expected Result | The currencies are reversed (EUR→USD becomes USD→EUR) and the product of the two rates is approximately 1 |
| Type | Positive |
| Status |  |

### WL-004 — Verify that a negative amount shows a validation error and no conversion

| Field | Value |
|---|---|
| Test ID | WL-004 |
| Function | test_wl_004_negative_amount_shows_error |
| Title | Verify that a negative amount shows a validation error and no conversion |
| Preconditions | The user is registered and logged in&lt;br&gt;- The user is on the Wallets page |
| Test Description | Verify that the Conversion preview rejects a negative amount |
| Steps | 1. Log in and open the Dashboard&lt;br&gt;2. Click “Wallets” in the sidebar&lt;br&gt;3. Enter a negative number in the Amount field |
| Test Data | Amount: -5 |
| Expected Result | The message “Enter a valid positive number.” is displayed and Converted amount shows “—” |
| Type | Negative |
| Status |  |

### WL-005 — Verify that letters in the Amount field show a validation error and no conversion

| Field | Value |
|---|---|
| Test ID | WL-005 |
| Function | test_wl_005_letters_in_amount_show_error |
| Title | Verify that letters in the Amount field show a validation error and no conversion |
| Preconditions | The user is registered and logged in&lt;br&gt;- The user is on the Wallets page |
| Test Description | Verify that the Conversion preview rejects non-numeric input |
| Steps | 1. Log in and open the Dashboard&lt;br&gt;2. Click “Wallets” in the sidebar&lt;br&gt; 3. Type letters in the Amount field<br>Test Data: Amount: abc |
| Test Data | Amount: abc |
| Expected Result | The message “Enter a valid positive number.” is displayed and Converted amount shows “—” |
| Type | Negative |
| Status |  |

### WL-006 — Verify that an amount of zero shows a validation error and no conversion

| Field | Value |
|---|---|
| Test ID | WL-006 |
| Function | test_wl_006_zero_amount_shows_error |
| Title | Verify that an amount of zero shows a validation error and no conversion |
| Preconditions | The user is registered and logged in&lt;br&gt;- The user is on the Wallets page |
| Test Description | Verify that the Conversion preview rejects zero |
| Steps | 1. Log in and open the Dashboard&lt;br&gt;2. Click “Wallets” in the sidebar&lt;br&gt; 3. Enter 0 in the Amount field |
| Test Data | Amount: 0 |
| Expected Result | The message “Enter a valid positive number.” is displayed and Converted amount shows “—” (to be confirmed against actual behavior) |
| Type | Negative |
| Status |  |

## [Send Money](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=731066235#731066235)

מקרי בדיקה מלאים/חלקיים: 20.

### PC-001 — Add payment card successfully

| Field | Value |
|---|---|
| Test ID | PC-001 |
| Function | test_pc_001_add_payment_card_successfully |
| Title | Add payment card successfully |
| Preconditions | 1. User is logged in.<br><br>2. Payment Cards page is accessible from the sidebar.<br><br>3. The test environment accepts the provided example card. |
| Test Description | Verify that a valid payment card can be added and displayed correctly. If the matching card already exists, verify it without creating a duplicate. |
| Steps | 1. Open the Payment Cards page.<br><br>2. Search for a card matching the cardholder, last four digits, and expiry date.<br><br>3. If no matching card exists, add the card.<br><br>4. Verify that the matching row is visible.<br><br>5. Verify the cardholder name.<br><br>6. Verify the last four digits.<br><br>7. Verify the expiry date.<br><br>8. If the test created the card, remove it and verify it remains absent after page reload. |
| Test Data | Cardholder: JO<br><br>Card number: 4111 1111 1111 1111<br><br>Expiry: 03/30<br><br>CVV: 737 |
| Expected Result | 1. A matching card row is visible.<br><br>2. Cardholder name is JO.<br><br>3. Last four digits are 1111.<br><br>4. Expiry is 03/30.<br><br>5. If created by the test, the card is removed successfully and remains absent after reload. |
| Type | Positive |
| Status |  |

### PC-002 — Reject card with invalid number

| Field | Value |
|---|---|
| Test ID | PC-002 |
| Function | test_pc_002_rejects_card_with_invalid_number |
| Title | Reject card with invalid number |
| Preconditions | 1. User is logged in.<br><br>2. Payment Cards page is accessible from the sidebar. |
| Test Description | Verify that the application rejects a card number that fails checksum validation and does not add it to the Payment Cards list. |
| Steps | 1. Open the Payment Cards page.<br><br>2. Submit a new card using the invalid card number.<br><br>3. Verify that an error dialog is displayed.<br><br>4. Verify the checksum validation message.<br><br>5. Verify that no matching card row appears in the list.<br>Test Data |
| Test Data | Cardholder: INVALID CARD<br><br>Card number: 4111 1111 1111 1112<br><br>Expiry: 03/30<br><br>CVV: 737 |
| Expected Result | 1. An error dialog is visible.<br><br>2. The dialog displays: Card number is not valid (checksum failed).<br><br>3. No card row matching INVALID CARD, last four digits 1112, and expiry 03/30 is present. |
| Type | Negative |
| Status |  |

### PC-003 — Remove payment card

| Field | Value |
|---|---|
| Test ID | PC-003 |
| Function | test_pc_003_remove_payment_card |
| Title | Remove payment card |
| Preconditions | 1. User is logged in.<br><br>2. Payment Cards page is accessible.<br><br>3. The application allows adding and removing payment cards. |
| Test Description | Verify that a payment card can be removed and that the deletion persists after reloading the page. |
| Steps | 1. Generate a unique cardholder name for this test run.<br><br>2. Open the Payment Cards page.<br><br>3. Configure the confirmation dialog to be accepted.<br><br>4. Add a card using the generated name and test data.<br><br>5. Verify that exactly one matching row appears.<br><br>6. Remove the matching card.<br><br>7. Verify that no matching row remains.<br><br>8. Reload the page and wait for the cards to load.<br><br>9. Verify that the removed card is still absent.<br><br>10. If the card still exists during cleanup, remove it and verify its absence. |
| Test Data | Cardholder: DEL + unique 6-character suffix<br><br>Card number: 4111 1111 1111 1111<br><br>Expiry: 03/30<br><br>CVV: 737 |
| Expected Result | 1. Exactly one matching row appears after adding the card.<br><br>2. The card is removed successfully.<br><br>3. No matching row remains immediately after deletion.<br><br>4. After reload, the removed card remains absent.<br>Type |
| Type | Positive |
| Status |  |

### TH-001 — Display transaction history and pagination

| Field | Value |
|---|---|
| Test ID | TH-001 |
| Function | test_th_001_history_page_shows_transactions_and_pagination |
| Title | Display transaction history and pagination |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. At least one transaction is available. |
| Test Description | Verify that the Transaction History page displays its date fields, filters, transaction list, transaction count, and pagination controls. |
| Steps | 1. Open Transaction History.<br><br>2. Verify the From date field.<br><br>3. Verify the To date field.<br><br>4. Verify the Type and Currency labels.<br><br>5. Verify the first transaction row.<br><br>6. Verify the transaction count.<br><br>7. Verify the page indicator shows Page 1 of N.<br><br>8. Verify Previous is disabled on the first page. |
| Test Data | Existing transaction history. |
| Expected Result | 1. Date fields and Type/Currency labels are visible.<br><br>2. At least one transaction row and the count are visible.<br><br>3. Pagination indicator shows Page 1 of N.<br><br>4. Previous is disabled on the first page. |
| Type | Positive |
| Status |  |

### TH-002 — Filter transactions by type

| Field | Value |
|---|---|
| Test ID | TH-002 |
| Function | test_th_002_type_filter_shows_matching_transactions |
| Title | Filter transactions by type |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. Transactions of the selected type are available. |
| Test Description | Verify that selecting a transaction type filters the list so that all displayed rows match the selected type. |
| Steps | 1. Open Transaction History.<br><br>2. Record the transaction count.<br><br>3. Select a transaction type.<br><br>4. Verify that the transaction count changes.<br><br>5. Verify that the first displayed row contains the selected type.<br><br>6. Verify that every displayed row contains the selected type. |
| Test Data | Parameterized values: Sent, Received. |
| Expected Result | 1. Transaction count changes after selecting the type.<br><br>2. The first row and all displayed rows contain the selected type. |
| Type | Positive |
| Status |  |

### TH-003 — Filter transactions by type and currency

| Field | Value |
|---|---|
| Test ID | TH-003 |
| Function | test_th_003_currency_filter_shows_matching_transactions |
| Title | Filter transactions by type and currency |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. Matching transactions exist for the configured combinations. |
| Test Description | Verify that applying transaction type and currency filters displays only transactions matching both criteria |
| Steps | 1. Open Transaction History.<br><br>2. Select the configured transaction type.<br><br>3. Verify the count changes and the first row matches the selected type.<br><br>4. Record the count before applying the currency filter.<br><br>5. Select the configured currency.<br><br>6. Verify the count changes.<br><br>7. Verify the first row contains the expected currency symbol.<br><br>8. Verify every displayed row matches both filters. |
| Test Data | Sent + EUR → €<br><br>Received + ILS → ₪ |
| Expected Result | 1. Results match the selected type.<br><br>2. Count changes after applying the currency filter.<br><br>3. Every displayed row matches the selected type and currency. |
| Type | Positive |
| Status |  |

### TH-004 — Apply a valid broad date range

| Field | Value |
|---|---|
| Test ID | TH-004 |
| Function | test_th_004_valid_date_range_keeps_matching_transactions |
| Title | Apply a valid broad date range |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. Existing transactions are available within the configured date range. |
| Test Description | Verify that applying a valid broad date range preserves the existing matching transactions. |
| Steps | 1. Open Transaction History.<br><br>2. Record the transaction count.<br><br>3. Set From date to 2000-01-01 and To date to 2099-12-31.<br><br>4. Verify that the transaction count remains unchanged.<br><br>5. Verify that the first transaction row is visible. |
| Test Data | ֿFrom: 2000-01-01<br><br>To: 2099-12-31 |
| Expected Result | 1. Transaction count remains unchanged.<br><br>2. At least one transaction row remains visible. |
| Type | Positive |
| Status |  |

### TH-005 — Display empty state when date range has no transactions

| Field | Value |
|---|---|
| Test ID | TH-005 |
| Function | test_th_005_date_range_without_transactions_shows_empty_state |
| Title | Display empty state when date range has no transactions |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible. |
| Test Description | Verify that selecting a date range with no matching transactions displays the empty state and its guidance message. |
| Steps | 1. Open Transaction History.<br><br>2. Set From date to 1900-01-01 and To date to 1900-01-02.<br><br>3. Verify that the no-results indicator is visible.<br><br>4. Verify that the transaction list contains zero rows.<br><br>5. Verify that the message Try changing or clearing the filters. is visible. |
| Test Data | From: 1900-01-01<br><br>To: 1900-01-02 |
| Expected Result | 1. No-results state is visible.<br><br>2. Transaction list contains zero rows.<br><br>3. Guidance message is displayed. |
| Type | Negative |
| Status |  |

### TH-006 — Reject reversed date range with no transactions

| Field | Value |
|---|---|
| Test ID | TH-006 |
| Function | test_th_006_reversed_date_range_shows_no_transactions |
| Title | Reject reversed date range with no transactions |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible. |
| Test Description | Verify that a date range in which the start date is later than the end date returns no transactions. |
| Steps | 1. Open Transaction History.<br><br>2. Set From date to 2099-12-31 and To date to 2000-01-01.<br><br>3. Verify that the no-results state is visible.<br><br>4. Verify that the transaction list contains zero rows. |
| Test Data | From: 2099-12-31<br><br>To: 2000-01-01 |
| Expected Result | 1. No-results state is visible.<br><br>2. No transaction rows are displayed. |
| Type | Negative |
| Status |  |

### TH-007 — Clear all transaction history filters

| Field | Value |
|---|---|
| Test ID | TH-007 |
| Function | test_th_007_clear_resets_all_history_filters |
| Title | Clear all transaction history filters |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. Page supports Type, Currency, and date filters.<br><br>4. Known issue: Clear currently leaves the selected currency filter active. Test is marked xfail with strict=True. |
| Test Description | Verify that Clear resets the date fields and restores the Type and Currency filters to their default values. |
| Steps | 1. Open Transaction History.<br><br>2. Select transaction type Sent.<br><br>3. Select currency EUR.<br><br>4. Set date range to 2000-01-01 through 2099-12-31.<br><br>5. Click Clear.<br><br>6. Verify From date is empty.<br><br>7. Verify To date is empty.<br><br>8. Verify Type displays All types.<br><br>9. Verify Currency displays All currencies.<br><br>10. Verify the first transaction row is visible. |
| Test Data | Type: Sent<br><br>Currency: EUR<br><br>From: 2000-01-01<br><br>To: 2099-12-31 |
| Expected Result | 1. Both date fields are empty.<br><br>2. Type resets to All types.<br><br>3. Currency resets to All currencies.<br><br>4. Transaction rows are displayed again.<br><br>5. Current known behavior: Currency remains active, so the test is expected to fail (XFAIL) until fixed. |
| Type | Positive |
| Status |  |

### TH-008 — Navigate forward and backward through transaction pages

| Field | Value |
|---|---|
| Test ID | TH-008 |
| Function | test_th_008_pagination_moves_forward_and_back |
| Title | Navigate forward and backward through transaction pages |
| Preconditions | 1. User is logged in.<br><br>2. Transaction History page is accessible.<br><br>3. If multiple pages exist, enough transaction records are available to populate them. |
| Test Description | Verify that Next and Previous navigate between transaction pages and return to the original page. If only one page exists, verify the single-page state. |
| Steps | 1. Open Transaction History.<br><br>2. Check whether Next is disabled.<br><br>3. If disabled, verify Page 1 of 1 and end the test.<br><br>4. Otherwise, record the first row on page 1.<br><br>5. Click Next.<br><br>6. Verify Page 2 of N.<br><br>7. Verify the first row on page 2 is different from the first row on page 1.<br><br>8. Click Previous.<br><br>9. Verify the indicator returns to Page 1 of N.<br><br>10. Verify the original first row is displayed again. |
| Test Data | Existing transaction records and available page count. |
| Expected Result | 1. For a single page, indicator shows Page 1 of 1.<br><br>2. For multiple pages, Next navigates to page 2 and displays a different first row.<br><br>3. Previous returns to page 1 and the original first row is displayed. |
| Type | Positive |
| Status |  |

### SM-UTIL-001 — Verify review summary parsing for same currency

| Field | Value |
|---|---|
| Test ID | SM-UTIL-001 |
| Function | test_review_summary_parses_conversion_details |
| Title | Verify review summary parsing for same currency |
| Preconditions | Send Money page parsing utility is available. |
| Test Description | Verify that the review summary is parsed correctly when sender and recipient currencies are identical. |
| Steps | 1. Provide review text containing a transfer of ₪1.00.<br><br>2. Include sending currency ILS.<br><br>3. Include No conversion (same currency).<br><br>4. Include recipient amount ₪1.00.<br><br>5. Execute _parse_review_summary.<br><br>6. Compare the returned tuple with the expected values. |
| Test Data | Sending amount: 1.00 ILS<br><br>Exchange rate: 1<br><br>Receiving amount: 1.00 ILS |
| Expected Result | The function returns the correct sending amount, currencies, exchange rate, and receiving amount. |
| Type | Unit |
| Status |  |

### SM-UTIL-002 — Verify review summary parsing for cross-currency conversion

| Field | Value |
|---|---|
| Test ID | SM-UTIL-002 |
| Function | test_review_summary_parses_conversion_details |
| Title | Verify review summary parsing for cross-currency conversion |
| Preconditions | Send Money page parsing utility is available. |
| Test Description | Verify that the review summary is parsed correctly when currency conversion is required. |
| Steps | 1. Provide review text containing a transfer of $1,000.00.<br><br>2. Include sending currency USD.<br><br>3. Include exchange rate 1 USD = 0.92 EUR.<br><br>4. Include recipient amount €920.00.<br><br>5. Execute _parse_review_summary.<br><br>6. Compare the returned tuple with the expected values. |
| Test Data | Sending amount: 1,000 USD<br><br>Exchange rate: 0.92<br><br>Receiving amount: 920 EUR |
| Expected Result | The function correctly parses the sending amount, sending currency, exchange rate, receiving currency, and receiving amount. |
| Type | Unit |
| Status |  |

### SM-001 — Verify error for unregistered recipient email

| Field | Value |
|---|---|
| Test ID | SM-001 |
| Function | test_sm_001_unregistered_email_shows_error |
| Title | Verify error for unregistered recipient email |
| Preconditions | User is logged in. |
| Test Description | Verify that an error is displayed when the user attempts to send money to an email address that is not registered. |
| Steps | 1. Open the Send Money page.<br><br>2. Enter an unregistered email address.<br><br>3. Click Find Recipient.<br><br>4. Verify that the unregistered email error is displayed. |
| Test Data | notregistered123456@example.com |
| Expected Result | The system displays an error message indicating that the recipient email is not registered. |
| Type | Negative |
| Status |  |

### SM-002 — Verify successful money transfer to registered user

| Field | Value |
|---|---|
| Test ID | SM-002 |
| Function | test_sm_002_registered_user_transfer_completes |
| Title | Verify successful money transfer to registered user |
| Preconditions | 1. User is logged in.<br><br>2. A registered recipient account exists.<br><br>3. RECIPIENT_EMAIL is configured.<br><br>4. Sender wallet has sufficient balance for 1.00. |
| Test Description | Verify that a transfer to a registered user completes successfully, including exchange-rate calculation, wallet balance deduction, and transaction history recording. |
| Steps | 1. Open Transaction History and record the previous transaction ID, if available.<br><br>2. Open Send Money.<br><br>3. Enter the registered recipient email.<br><br>4. Click Find Recipient.<br><br>5. Verify that the recipient is displayed.<br><br>6. Retrieve recipient preferred currency.<br><br>7. Continue to the Amount step.<br><br>8. Enter 1.00.<br><br>9. Retrieve the selected wallet currency and balance.<br><br>10. Click Review Transfer.<br><br>11. Verify recipient details.<br><br>12. Verify sending amount and currency.<br><br>13. Verify exchange rate and receiving currency.<br><br>14. Verify exchange rate is positive.<br><br>15. If currencies are identical, verify rate equals 1.<br><br>16. Verify receiving amount equals the calculated amount after rounding.<br><br>17. Click Confirm &amp; Send.<br><br>18. Verify the irreversible-transfer warning.<br><br>19. Click Send Now.<br><br>20. Verify the Done step.<br><br>21. Open Wallets and verify the balance decreased by exactly 1.00.<br><br>22. Open Transaction History.<br><br>23. Open the latest transaction.<br><br>24. Verify that the transaction ID is new.<br><br>25. Verify completed status, recipient, sending amount, sending currency, receiving amount, and receiving currency. |
| Test Data | Recipient: RECIPIENT_EMAIL<br><br>Transfer amount: 1.00 |
| Expected Result | 1. Transfer completes successfully.<br><br>2. Exchange rate and receiving amount are correct.<br><br>3. Sender wallet balance decreases by exactly 1.00.<br><br>4. A new transaction is recorded.<br><br>5. Transaction status is Completed.<br><br>6. Transaction details match the executed transfer. |
| Type | Positive |
| Status |  |

### SM-003 — Verify user cannot send money to own account

| Field | Value |
|---|---|
| Test ID | SM-003 |
| Function | test_sm_003_cannot_send_money_to_self |
| Title | Verify user cannot send money to own account |
| Preconditions | User is logged in. |
| Test Description | Verify that the system prevents a user from sending money to their own email address. |
| Steps | 1. Open the Send Money page.<br><br>2. Wait for the Recipient step.<br><br>3. Enter the logged-in user's email address.<br><br>4. Click Find Recipient.<br><br>5. Verify that the self-transfer error is visible.<br><br>6. Verify that the user remains on the Recipient step.<br><br>7. Verify that the Continue button is not displayed. |
| Test Data | EMAIL – logged-in user's email address. |
| Expected Result | The system displays a self-transfer error and prevents the user from continuing. |
| Type | Negative |
| Status |  |

### SM-004-A — Verify zero amount is rejected in I send mode

| Field | Value |
|---|---|
| Test ID | SM-004-A |
| Function | test_sm_004_invalid_amount_shows_error_and_blocks_transfer |
| Title | Verify zero amount is rejected in I send mode |
| Preconditions | 1. User is logged in.<br><br>2. A registered recipient exists.<br><br>3. RECIPIENT_EMAIL is configured. |
| Test Description | Verify that the system rejects a zero transfer amount when I send mode is selected. |
| Steps | 1. Open Send Money.<br><br>2. Enter a registered recipient email.<br><br>3. Find the recipient and continue.<br><br>4. Select I send mode.<br><br>5. Enter amount 0.<br><br>6. Click Review Transfer.<br><br>7. Verify the error message.<br><br>8. Verify the user remains on the Amount step.<br><br>9. Verify Confirm &amp; Send is not displayed. |
| Test Data | Amount: 0<br><br>Amount mode: I send |
| Expected Result | The system displays Amount must be greater than zero. and blocks the transfer. |
| Type | Negative |
| Status |  |

### SM-004-B — Verify amount exceeding balance is rejected in I send mode

| Field | Value |
|---|---|
| Test ID | SM-004-B |
| Function | test_sm_004_invalid_amount_shows_error_and_blocks_transfer |
| Title | Verify amount exceeding balance is rejected in I send mode |
| Preconditions | 1. User is logged in.<br><br>2. A registered recipient exists.<br><br>3. Available wallet balance can be retrieved. |
| Test Description | Verify that the system rejects a sending amount greater than the available wallet balance. |
| Steps | 1. Open Send Money.<br><br>2. Enter a registered recipient email.<br><br>3. Find the recipient and continue.<br><br>4. Select I send mode.<br><br>5. Retrieve the available wallet balance.<br><br>6. Enter an amount equal to the available balance + 0.01.<br><br>7. Click Review Transfer.<br><br>8. Verify the insufficient-balance error contains the available amount.<br><br>9. Verify the user remains on the Amount step.<br><br>10. Verify Confirm &amp; Send is not displayed. |
| Test Data | Amount = Available balance + 0.01<br><br>Amount mode: I send |
| Expected Result | The system displays an insufficient-balance error containing the available balance and prevents the transfer. |
| Type | Negative |
| Status |  |

### SM-004-C — Verify zero amount is rejected in Recipient gets mode

| Field | Value |
|---|---|
| Test ID | SM-004-C |
| Function | test_sm_004_invalid_amount_shows_error_and_blocks_transfer |
| Title | Verify zero amount is rejected in Recipient gets mode |
| Preconditions | 1. User is logged in.<br><br>2. A registered recipient exists.<br><br>3. RECIPIENT_EMAIL is configured. |
| Test Description | Verify that the system rejects a zero receiving amount when Recipient gets mode is selected. |
| Steps | 1. Open Send Money.<br><br>2. Enter a registered recipient email.<br><br>3. Find the recipient and continue.<br><br>4. Select Recipient gets mode.<br><br>5. Enter amount 0.<br><br>6. Click Review Transfer.<br><br>7. Verify the error message.<br><br>8. Verify the user remains on the Amount step.<br><br>9. Verify Confirm &amp; Send is not displayed. |
| Test Data | Amount: 0<br><br>Amount mode: Recipient gets |
| Expected Result | The system displays Amount must be greater than zero. and blocks the transfer. |
| Type | Negative |
| Status |  |

### SM-004-D — Verify amount exceeding balance is rejected in Recipient gets mode

| Field | Value |
|---|---|
| Test ID | SM-004-D |
| Function | test_sm_004_invalid_amount_shows_error_and_blocks_transfer |
| Title | Verify amount exceeding balance is rejected in Recipient gets mode |
| Preconditions |  |
| Test Description |  |
| Steps |  |
| Test Data |  |
| Expected Result |  |
| Type |  |
| Status |  |

## [Transaction History](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=140121152#140121152)

מקרי בדיקה מלאים/חלקיים: 9.

### TH-001 — Display transaction history and pagination

| Field | Value |
|---|---|
| Test ID | TH-001 |
| Function | test_th_001_history_page_shows_transactions_and_pagination |
| Title | Display transaction history and pagination |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. At least one transaction is available. |
| Test Description | Verify that the Transaction History page displays its date fields, transaction filters, transaction list, transaction count, and pagination controls. |
| Steps | 1. Open the Transaction History page. <br>2. Verify that the From date field is visible. <br>3. Verify that the To date field is visible. <br>4. Verify that the Type and Currency labels are visible. <br>5. Verify that the first transaction row is visible. <br>6. Verify that the transaction count is visible. <br>7. Verify that the page indicator shows Page 1 of [number of pages]. <br>8. Verify that the Previous button is disabled on the first page. |
| Test Data | No specific test data; uses existing transaction history. |
| Expected Result | 1. Date fields and Type/Currency labels are visible. <br>2. At least one transaction row and the transaction count are visible. <br>3. Pagination indicator matches the format Page 1 of N. <br>4. Previous is disabled on the first page. |
| Type | Positive |
| Status |  |

### TH-002 — Filter transactions by type

| Field | Value |
|---|---|
| Test ID | TH-002 |
| Function | test_th_002_type_filter_shows_matching_transactions |
| Title | Filter transactions by type |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. Transactions of the selected type (Sent or Received) are available. |
| Test Description | Verify that selecting a transaction type filters the list so that all displayed rows match the selected type. |
| Steps | 1. Open the Transaction History page. <br>2. Record the transaction count before applying the filter. <br>3. Select a transaction type (Sent or Received). <br>4. Verify that the transaction count changes. <br>5. Verify that the first displayed row contains the selected type. <br>6. Verify that every displayed row contains the selected type. |
| Test Data | Parameterized values: - Sent - Received |
| Expected Result | 1. The transaction count changes after selecting the type. <br>2. The first row and every displayed row contain the selected type label followed by the expected separator. |
| Type | Positive |
| Status |  |

### TH-003 — Filter transactions by type and currency

| Field | Value |
|---|---|
| Test ID | TH-003 |
| Function | test_th_003_currency_filter_shows_matching_transactions |
| Title | Filter transactions by type and currency |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. Matching transactions exist for the configured type/currency combinations. |
| Test Description | Verify that applying a transaction type filter followed by a currency filter displays only transactions matching both selected criteria. |
| Steps | 1. Open the Transaction History page. <br>2. Select the configured transaction type. <br>3. Verify that the transaction count changes and the first row matches the selected type. <br>4. Record the transaction count before applying the currency filter. <br>5. Select the configured currency. <br>6. Verify that the transaction count changes. <br>7. Verify that the first row contains the expected currency symbol. <br>8. Verify that every displayed row matches both the selected type and currency symbol. |
| Test Data | Parameterized combinations: - Sent + EUR → € - Received + ILS → ₪ |
| Expected Result | 1. The type-filtered results match the selected type. <br>2. The count changes after applying the currency filter. <br>3. Every displayed row contains the selected type and the corresponding currency symbol. |
| Type | Positive |
| Status |  |

### TH-004 — Apply a valid broad date range

| Field | Value |
|---|---|
| Test ID | TH-004 |
| Function | test_th_004_valid_date_range_keeps_matching_transactions |
| Title | Apply a valid broad date range |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. Existing transactions are available within the configured broad date range. |
| Test Description | Verify that applying a valid broad date range preserves the existing matching transactions. |
| Steps | 1. Open the Transaction History page. <br>2. Record the transaction count before applying the date range. <br>3. Set From date to 2000-01-01 and To date to 2099-12-31. <br>4. Verify that the transaction count remains unchanged. <br>5. Verify that the first transaction row is visible. |
| Test Data | From date: 2000-01-01 To date: 2099-12-31 |
| Expected Result | 1. The transaction count is unchanged after applying the broad valid date range. <br>2. At least one transaction row remains visible. |
| Type | Positive |
| Status |  |

### TH-005 — Display empty state when date range has no transactions

| Field | Value |
|---|---|
| Test ID | TH-005 |
| Function | test_th_005_date_range_without_transactions_shows_empty_state |
| Title | Display empty state when date range has no transactions |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. |
| Test Description | Verify that selecting a date range with no matching transactions displays the empty state and its guidance message. |
| Steps | 1. Open the Transaction History page.<br>2. Set From date to 1900-01-01 and To date to 1900-01-02. <br>3. Verify that the no-results indicator is visible. <br>4. Verify that the transaction list contains zero rows. <br>5. Verify that the message "Try changing or clearing the filters." is visible. |
| Test Data | From date: 1900-01-01 To date: 1900-01-02 |
| Expected Result | 1. The no-results state is visible. <br>2. The transaction list contains zero rows. <br>3. The guidance message "Try changing or clearing the filters." is displayed. |
| Type | Negative |
| Status |  |

### TH-006 — Reject reversed date range with no transactions

| Field | Value |
|---|---|
| Test ID | TH-006 |
| Function | test_th_006_reversed_date_range_shows_no_transactions |
| Title | Reject reversed date range with no transactions |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. |
| Test Description | Verify that a date range in which the start date is later than the end date returns no transactions. |
| Steps | 1. Open the Transaction History page. <br>2. Set From date to 2099-12-31 and To date to 2000-01-01. <br>3. Verify that the no-results state is visible. <br>4. Verify that the transaction list contains zero rows. |
| Test Data | From date: 2099-12-31 To date: 2000-01-01 |
| Expected Result | 1. The no-results state is visible. <br>2. No transaction rows are displayed. |
| Type | Negative |
| Status |  |

### TH-007 — Clear all transaction history filters

| Field | Value |
|---|---|
| Test ID | TH-007 |
| Function | test_th_007_clear_resets_all_history_filters |
| Title | Clear all transaction history filters |
| Preconditions | 1. User is logged in. 2. Transaction History page is accessible. 3. The page supports type, currency, and date filters. 4. Current implementation has a known issue: Clear leaves the selected currency filter active; the test is marked xfail with strict=True. |
| Test Description | Verify that the Clear action resets the date fields and restores the Type and Currency filters to their default values. This test is expected to fail until the known currency-reset issue is fixed. |
| Steps | 1. Open the Transaction History page. 2. Select transaction type Sent. 3. Select currency EUR. 4. Set the date range to 2000-01-01 through 2099-12-31. 5. Click Clear. 6. Verify that the From date field is empty. 7. Verify that the To date field is empty. 8. Verify that the Type filter displays All types. 9. Verify that the Currency filter displays All currencies. 10. Verify that the first transaction row is visible. |
| Test Data | Type: Sent Currency: EUR From date: 2000-01-01 To date: 2099-12-31 |
| Expected Result | 1. Both date fields are empty. <br>2. Type filter is reset to All types. <br>3. Currency filter is reset to All currencies. <br>4. Transaction rows are displayed again. <br>5. Current known behavior: the currency filter remains active, so this test is expected to fail (XFAIL) until fixed. |
| Type | Positive |
| Status |  |

### TH-008 — Navigate forward and backward through transaction pages

| Field | Value |
|---|---|
| Test ID | TH-008 |
| Function | test_th_008_pagination_moves_forward_and_back |
| Title | Navigate forward and backward through transaction pages |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. If multiple pages exist, the transaction list contains enough records to populate them. |
| Test Description | Verify that the Next and Previous controls navigate between transaction pages and return to the original page. If only one page exists, verify the single-page state. |
| Steps | 1. Open the Transaction History page. <br>2. Check whether the Next button is disabled. <br>3. If disabled, verify that the page indicator shows Page 1 of 1 and end the test. <br>4. Otherwise, record the first row on page 1. <br>5. Click Next. <br>6. Verify that the page indicator shows Page 2 of N. <br>7. Verify that the first row on page 2 is visible and differs from the first row on page 1. <br>8. Click Previous. <br>9. Verify that the page indicator returns to Page 1 of N. <br>10. Verify that the first row contains the identifying text from the original first-page row. |
| Test Data | No fixed test data; uses existing transaction records and available page count. |
| Expected Result | 1. For a single-page result, the indicator shows Page 1 of 1. <br>2. For multiple pages, Next navigates to page 2 and displays a different first row. <br>3. Previous returns to page 1 and the original first row is identified by its recorded text. |
| Type | Positive |
| Status |  |

### TH-009 — Open and close transaction details

| Field | Value |
|---|---|
| Test ID | TH-009 |
| Function | test_th_009_transaction_row_opens_and_closes_details |
| Title | Open and close transaction details |
| Preconditions | 1. User is logged in. <br>2. Transaction History page is accessible. <br>3. At least one transaction is available. |
| Test Description | Verify that selecting a transaction opens its details, that the required detail fields contain values, that the transaction status is completed, and that an exchange rate is displayed when the sending and receiving currencies differ. |
| Steps | 1. Open the Transaction History page. <br>2. Select/open a transaction row. <br>3. For each required field, verify that its value is visible and non-empty: Transaction ID, Date &amp; time, Type, Status, Sender, Recipient, Amount sent, Sending currency, and Amount received. <br>4. Verify that Status is completed. <br>5. Extract the receiving currency code from the Amount received value. <br>6. If the receiving currency differs from the sending currency, verify that Exchange rate is visible and non-empty. <br>7. Close the transaction details. <br>8. Verify that no dialog remains open. |
| Test Data | Uses an existing transaction. Required detail labels: Transaction ID; Date &amp; time; Type; Status; Sender; Recipient; Amount sent; Sending currency; Amount received. Expected status: completed. |
| Expected Result | 1. Transaction details are displayed. <br>2. All required fields are visible and contain non-empty values. <br>3. Status is completed. <br>4. If sending and receiving currencies differ, Exchange rate is visible and non-empty. <br>5. Closing the details removes the dialog. |
| Type | Positive |
| Status |  |

## [Payment Cards](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=1740381426#1740381426)

מקרי בדיקה מלאים/חלקיים: 3.

### PC-001 — Add payment card successfully

| Field | Value |
|---|---|
| Test ID | PC-001 |
| Function | test_pc_001_add_payment_card_successfully |
| Title | Add payment card successfully |
| Preconditions | 1. User is logged in. <br>2. Payment Cards page is accessible from the sidebar. <br>3. The test environment accepts the provided example card. |
| Test Description | Verify that a valid payment card can be added and that the card is displayed correctly in the Payment Cards list. If the matching card already exists, verify it without creating a duplicate. |
| Steps | 1. Open the Payment Cards page from the sidebar. <br>2. Search for a card matching the cardholder, last four digits, and expiry date. <br>3. If no matching card exists, add the card using the test data. <br>4. Verify that the matching card row is visible. <br>5. Verify that the row contains the cardholder name. <br>6. Verify that the row contains the last four digits of the card number. <br>7. Verify that the row displays the expiry date in the expected format. <br>8. If this test created the card, remove it, confirm that it no longer appears, reload the page, wait for the cards to load, and confirm that it remains absent. |
| Test Data | Cardholder: JO Card number: 4111 1111 1111 1111 Expiry: 03/30 CVV: 737 |
| Expected Result | 1. A matching card row is visible. <br>2. The row displays cardholder name JO. <br>3. The row displays the last four digits 1111. <br>4. The row displays Exp 03/30. <br>5. If the test created the card, cleanup removes it successfully and it remains absent after page reload. |
| Type | Positive |
| Status |  |

### PC-002 — Reject card with invalid number

| Field | Value |
|---|---|
| Test ID | PC-002 |
| Function | test_pc_002_rejects_card_with_invalid_number |
| Title | Reject card with invalid number |
| Preconditions | 1. User is logged in. <br>2. Payment Cards page is accessible from the sidebar. |
| Test Description | Verify that the application rejects a card number that fails checksum validation and does not add the invalid card to the Payment Cards list. |
| Steps | 1. Open the Payment Cards page from the sidebar. <br>2. Submit a new card using the invalid card number in the test data. <br>3. Verify that an error dialog is displayed. <br>4. Verify that the dialog contains the expected checksum validation message. <br>5. Verify that no matching row for the invalid card appears in the cards list. |
| Test Data | Cardholder: INVALID CARD Card number: 4111 1111 1111 1112 Expiry: 03/30 CVV: 737 |
| Expected Result | 1. An error dialog is visible. <br>2. The dialog displays: "Card number is not valid (checksum failed)." <br>3. No card row matching INVALID CARD, last four digits 1112, and expiry 03/30 is present. |
| Type | Negative |
| Status |  |

### PC-003 — Remove payment card

| Field | Value |
|---|---|
| Test ID | PC-003 |
| Function | test_pc_003_remove_payment_card |
| Title | Remove payment card |
| Preconditions | 1. User is logged in. <br>2. Payment Cards page is accessible from the sidebar. <br>3. The application allows adding and removing payment cards. |
| Test Description | Verify that a payment card can be removed from the Payment Cards list and that the deletion persists after reloading the page. |
| Steps | 1. Generate a unique cardholder name for this test run. <br>2. Open the Payment Cards page from the sidebar. <br>3. Configure the confirmation dialog to be accepted. <br>4. Add a card using the generated cardholder name and the test data. <br>5. Verify that exactly one matching card row appears. <br>6. Remove the matching card. <br>7. Verify that no matching row remains. <br>8. Reload the page and wait for the cards to load. <br>9. Verify again that the removed card is absent. <br>10. In the cleanup step, if the card still exists, remove it and verify that it is absent. |
| Test Data | Cardholder: DEL + unique 6-character suffix (generated per run) Card number: 4111 1111 1111 1111 Expiry: 03/30 CVV: 737 |
| Expected Result | 1. Exactly one matching card row is displayed after adding the card. <br>2. The matching row is removed successfully. <br>3. No matching row remains immediately after deletion. <br>4. After page reload, the Payment Cards page is visible and the removed card remains absent. |
| Type | Positive |
| Status |  |

## [Bank Accounts](https://docs.google.com/spreadsheets/d/13Z_rnY00DSV52xQUP_gPissQg31Pgc2X6n6vILiOY3s/edit?gid=378273149#378273149)

מקרי בדיקה מלאים/חלקיים: 13.

### BA-001 — Page loads with title, notice and Add button

| Field | Value |
|---|---|
| Test ID | BA-001 |
| Function | test_ba_001_page_loads_with_title_notice_and_add_button |
| Title | Page loads with title, notice and Add button |
| Preconditions | User is logged in to DummyPay and navigated to /bank-accounts |
| Test Description | Verify that the Bank Accounts page loads with its title, simulation notice, and Add button |
| Steps | 1. Open Bank Accounts page from sidebar<br><br>2. Check page heading, notice text, and Add button visibility |
| Test Data | URL: /bank-accounts |
| Expected Result | Page title (Bank Accounts), notice (Bank accounts in DummyPay are simulated), and Add bank account button are visible |
| Type | Positive |
| Status |  |

### BA-002 — Add dialog shows fields and Cancel closes it

| Field | Value |
|---|---|
| Test ID | BA-002 |
| Function | test_ba_002_add_dialog_shows_fields_and_cancel_closes_it |
| Title | Add dialog shows fields and Cancel closes it |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that the Add dialog displays all input fields and closes when clicking Cancel |
| Steps | 1. Click Add bank account<br><br>2. Verify all form fields are visible<br><br>3. Click Cancel |
| Test Data | Fields: Account holder name, Bank name, Country, Currency, IBAN or account number |
| Expected Result | Dialog opens with all fields visible, and clicking Cancel closes the dialog |
| Type | Positive |
| Status |  |

### BA-003 — Add valid account appears in list

| Field | Value |
|---|---|
| Test ID | BA-003 |
| Function | test_ba_003_add_valid_account_appears_in_list |
| Title | Add valid account appears in list |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that adding a valid simulated bank account succeeds and displays it in the list |
| Steps | 1. Click Add bank account<br><br>2. Fill valid holder, bank, country, currency, and account number<br><br>3. Submit the form |
| Test Data | Holder: BA &lt;unique&gt;, Bank: Test Bank, Country: 1st option, Currency: 1st option, Number: 123456789012 |
| Expected Result | Dialog closes and the new bank account appears in the accounts list |
| Type | Positive |
| Status |  |

### BA-004 — Account number is masked in list

| Field | Value |
|---|---|
| Test ID | BA-004 |
| Function | test_ba_004_account_number_is_masked_in_list |
| Title | Account number is masked in list |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that the full account number is masked and only the last 4 digits are displayed |
| Steps | 1. Add a bank account with a 12-digit number<br><br>2. Inspect displayed text on the page |
| Test Data | Holder: BA &lt;unique&gt;, Bank: Test Bank, Number: 123456789012 |
| Expected Result | Last 4 digits (9012) are shown, and the full number (123456789012) is not displayed |
| Type | Positive |
| Status |  |

### BA-005 — Boundary account number lengths are accepted

| Field | Value |
|---|---|
| Test ID | BA-005 |
| Function | test_ba_005_boundary_account_number_lengths_are_accepted |
| Title | Boundary account number lengths are accepted |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that minimum (4 digits) and maximum (20 digits) account numbers are accepted |
| Steps | 1. Click Add bank account<br><br>2. Fill valid holder, bank, country, currency, and boundary number<br><br>3. Submit the form |
| Test Data | Min: 1234<br><br>Max: 12345678901234567890 |
| Expected Result | Dialog closes and the account is added to the list for both boundary lengths |
| Type | Positive |
| Status |  |

### BA-006 — Remove account deletes it permanently

| Field | Value |
|---|---|
| Test ID | BA-006 |
| Function | test_ba_006_remove_account_deletes_it_permanently |
| Title | Remove account deletes it permanently |
| Preconditions | User is on the Bank Accounts page and a bank account exists |
| Test Description | Verify that removing an account deletes it immediately and remains deleted after reload |
| Steps | 1. Add a bank account<br><br>2. Click Remove on the account card<br><br>3. Confirm removal in the confirmation dialog<br><br>4. Reload the page |
| Test Data | Holder: BA &lt;unique&gt;, Bank: Test Bank, Number: 123456789012 |
| Expected Result | Account is removed from the list and does not reappear after page reload |
| Type | Positive |
| Status |  |

### BA-007 — Empty form is rejected

| Field | Value |
|---|---|
| Test ID | BA-007 |
| Function | test_ba_007_empty_form_is_rejected |
| Title | Empty form is rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that submitting an empty Add bank account form is rejected |
| Steps | 1. Click Add bank account<br><br>2. Leave all fields empty / unselected<br><br>3. Click Add bank account inside dialog |
| Test Data | All fields empty, Country &amp; Currency unselected |
| Expected Result | Dialog stays open, validation feedback is shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-008 — Missing account holder name is rejected

| Field | Value |
|---|---|
| Test ID | BA-008 |
| Function | test_ba_008_missing_account_holder_name_is_rejected |
| Title | Missing account holder name is rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that submitting without an account holder name is rejected |
| Steps | 1. Click Add bank account<br><br>2. Leave holder empty, fill bank, country, currency, and number<br><br>3. Submit the form |
| Test Data | Holder: empty, Bank: Test Bank, Number: 123456789012 |
| Expected Result | Dialog stays open, validation feedback is shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-009 — Account number too short is rejected

| Field | Value |
|---|---|
| Test ID | BA-009 |
| Function | test_ba_009_account_number_too_short_is_rejected |
| Title | Account number too short is rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that a 3-digit account number (below minimum length) is rejected |
| Steps | 1. Click Add bank account<br><br>2. Fill valid details with a 3-digit number<br><br>3. Submit the form |
| Test Data | Holder: Short Number, Bank: Test Bank, Number: 123 |
| Expected Result | Dialog stays open, validation feedback is shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-010 — Account number too long is rejected

| Field | Value |
|---|---|
| Test ID | BA-010 |
| Function | test_ba_010_account_number_too_long_is_rejected |
| Title | Account number too long is rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that a 21-digit account number (above maximum length) is rejected |
| Steps | 1. Click Add bank account<br><br>2. Fill valid details with a 21-digit number<br><br>3. Submit the form |
| Test Data | Holder: Long Number, Bank: Test Bank, Number: 111111111111111111111 |
| Expected Result | Dialog stays open, validation feedback is shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-011 — Letters in account number are rejected

| Field | Value |
|---|---|
| Test ID | BA-011 |
| Function | test_ba_011_letters_in_account_number_are_rejected |
| Title | Letters in account number are rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that letters in the account number are rejected with an invalid format message |
| Steps | 1. Click Add bank account<br><br>2. Fill valid details with letters in the number field<br><br>3. Submit the form |
| Test Data | Holder: Letters Number, Bank: Test Bank, Number: ABCD1234 |
| Expected Result | Dialog stays open, "IBAN format is not valid." is shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-012 — Missing country and currency is rejected

| Field | Value |
|---|---|
| Test ID | BA-012 |
| Function | test_ba_012_missing_country_and_currency_is_rejected |
| Title | Missing country and currency is rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that submitting without choosing country and currency is rejected |
| Steps | 1. Click Add bank account<br><br>2. Fill holder, bank, and number without selecting country/currency<br><br>3. Submit the form |
| Test Data | Holder: No Country, Bank: Test Bank, Number: 123456789012, Country &amp; Currency: unselected |
| Expected Result | Dialog stays open, "Choose a supported country." and "Choose a supported currency." are shown, and no account is added |
| Type | Negative |
| Status |  |

### BA-013 — Digits in account holder name are rejected

| Field | Value |
|---|---|
| Test ID | BA-013 |
| Function | test_ba_013_digits_in_account_holder_name_are_rejected |
| Title | Digits in account holder name are rejected |
| Preconditions | User is on the Bank Accounts page |
| Test Description | Verify that digits in the account holder name field are rejected |
| Steps | 1. Click Add bank account<br><br>2. Enter digits in holder name and fill other valid fields<br><br>3. Submit the form |
| Test Data | Holder: 54fvgsv, Bank: Test Bank, Number: 123456789012 |
| Expected Result | Dialog stays open, "Account holder name may only contain letters" is shown, and no account is added |
| Type | Negative |
| Status |  |