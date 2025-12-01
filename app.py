import streamlit as st
import preprocessor,helper
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
plt.ioff()  # Turn off interactive mode

st.sidebar.title("Whatsapp Chat Analyzer")

uploaded_file = st.sidebar.file_uploader("Choose a file")
if uploaded_file is not None:
    bytes_data = uploaded_file.getvalue()
    try:
        data = bytes_data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            data = bytes_data.decode("utf-8-sig")  # Try with BOM
        except:
            data = bytes_data.decode("latin-1")  # Fallback to latin-1
    
    # Debug: Show first few lines of the file
    st.sidebar.text("File preview (first 500 chars):")
    st.sidebar.text(data[:500])
    
    df = preprocessor.preprocess(data)
    
    # Debug: Show dataframe info
    st.sidebar.text(f"Rows processed: {len(df)}")
    
    if len(df) == 0:
        st.error("⚠️ No messages found in the file. Please check:")
        st.info("1. The file is a WhatsApp chat export (.txt file)")
        st.info("2. Export format: 'Without Media'")
        st.info("3. Date format should be: DD/MM/YYYY, HH:MM - or MM/DD/YYYY, HH:MM -")
        st.stop()

    # fetch unique users
    user_list = df['user'].unique().tolist()
    if 'group_notification' in user_list:
        user_list.remove('group_notification')
    user_list.sort()
    user_list.insert(0,"Overall")

    selected_user = st.sidebar.selectbox("Show analysis wrt",user_list)

    if st.sidebar.button("Show Analysis"):

        # Stats Area
        num_messages, words, num_media_messages, num_links = helper.fetch_stats(selected_user,df)
        st.title("Top Statistics")
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.header("Total Messages")
            st.title(num_messages)
        with col2:
            st.header("Total Words")
            st.title(words)
        with col3:
            st.header("Media Shared")
            st.title(num_media_messages)
        with col4:
            st.header("Links Shared")
            st.title(num_links)

        # monthly timeline
        st.title("Monthly Timeline")
        try:
            timeline = helper.monthly_timeline(selected_user,df)
            if not timeline.empty:
                fig,ax = plt.subplots(figsize=(10, 5))
                ax.plot(timeline['time'], timeline['message'],color='green')
                plt.xticks(rotation='vertical')
                plt.tight_layout()
                st.pyplot(fig)
            else:
                st.info("No timeline data available.")
        except Exception as e:
            st.error(f"Error creating monthly timeline: {str(e)}")

        # daily timeline
        st.title("Daily Timeline")
        try:
            daily_timeline = helper.daily_timeline(selected_user, df)
            if not daily_timeline.empty:
                fig, ax = plt.subplots(figsize=(10, 5))
                ax.plot(daily_timeline['only_date'], daily_timeline['message'], color='black')
                plt.xticks(rotation='vertical')
                plt.tight_layout()
                st.pyplot(fig)
            else:
                st.info("No daily timeline data available.")
        except Exception as e:
            st.error(f"Error creating daily timeline: {str(e)}")

        # activity map
        st.title('Activity Map')
        col1,col2 = st.columns(2)

        with col1:
            st.header("Most busy day")
            try:
                busy_day = helper.week_activity_map(selected_user,df)
                if not busy_day.empty:
                    fig,ax = plt.subplots(figsize=(8, 5))
                    ax.bar(busy_day.index,busy_day.values,color='purple')
                    plt.xticks(rotation='vertical')
                    plt.tight_layout()
                    st.pyplot(fig)
                else:
                    st.info("No data available.")
            except Exception as e:
                st.error(f"Error: {str(e)}")

        with col2:
            st.header("Most busy month")
            try:
                busy_month = helper.month_activity_map(selected_user, df)
                if not busy_month.empty:
                    fig, ax = plt.subplots(figsize=(8, 5))
                    ax.bar(busy_month.index, busy_month.values,color='orange')
                    plt.xticks(rotation='vertical')
                    plt.tight_layout()
                    st.pyplot(fig)
                else:
                    st.info("No data available.")
            except Exception as e:
                st.error(f"Error: {str(e)}")

        st.title("Weekly Activity Map")
        user_heatmap = helper.activity_heatmap(selected_user,df)
        if user_heatmap.empty or user_heatmap.shape[0] == 0 or user_heatmap.shape[1] == 0:
            st.info("No data available for the activity heatmap.")
        else:
            try:
                fig,ax = plt.subplots(figsize=(10, 6))
                sns.heatmap(user_heatmap, ax=ax)
                plt.tight_layout()
                st.pyplot(fig)
            except (ValueError, TypeError) as e:
                st.info("Unable to generate activity heatmap. Data may be insufficient.")

        # finding the busiest users in the group(Group level)
        if selected_user == 'Overall':
            st.title('Most Busy Users')
            x,new_df = helper.most_busy_users(df)
            fig, ax = plt.subplots(figsize=(8, 5))

            col1, col2 = st.columns(2)

            with col1:
                try:
                    ax.bar(x.index, x.values,color='red')
                    plt.xticks(rotation='vertical')
                    plt.tight_layout()
                    st.pyplot(fig)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
            with col2:
                st.dataframe(new_df)

        # WordCloud
        st.title("Wordcloud")
        df_wc = helper.create_wordcloud(selected_user,df)
        if df_wc is None:
            st.info("No words available to generate wordcloud.")
        else:
            try:
                fig,ax = plt.subplots(figsize=(10, 6))
                ax.imshow(df_wc)
                ax.axis('off')
                plt.tight_layout()
                st.pyplot(fig)
            except Exception as e:
                st.error(f"Error displaying wordcloud: {str(e)}")

        # most common words
        most_common_df = helper.most_common_words(selected_user,df)

        st.title('Most commmon words')
        if most_common_df.empty or len(most_common_df) == 0:
            st.info("No common words available to display.")
        else:
            try:
                fig,ax = plt.subplots(figsize=(10, 6))
                ax.barh(most_common_df[0],most_common_df[1])
                plt.xticks(rotation='vertical')
                plt.tight_layout()
                st.pyplot(fig)
            except Exception as e:
                st.error(f"Error displaying common words: {str(e)}")

        # emoji analysis
        emoji_df = helper.emoji_helper(selected_user,df)
        st.title("Emoji Analysis")

        if emoji_df.empty or len(emoji_df) == 0:
            st.info("No emojis found in the chat.")
        else:
            col1,col2 = st.columns(2)

            with col1:
                st.dataframe(emoji_df)
            with col2:
                try:
                    fig,ax = plt.subplots(figsize=(8, 6))
                    ax.pie(emoji_df[1].head(),labels=emoji_df[0].head(),autopct="%0.2f")
                    plt.tight_layout()
                    st.pyplot(fig)
                except Exception as e:
                    st.error(f"Error displaying emoji chart: {str(e)}")











