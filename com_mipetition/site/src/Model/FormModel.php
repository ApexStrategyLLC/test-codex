<?php
/**
 * @package     Joomla.Site
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Site\Model;

\defined('_JEXEC') or die;

use Joomla\CMS\Factory;
use Joomla\CMS\MVC\Model\BaseDatabaseModel;
use Joomla\CMS\Language\Text;

/**
 * Model for handling petition form data.
 */
class FormModel extends BaseDatabaseModel
{
    public function getRecipients()
    {
        $db = $this->getDatabase();
        $query = $db->getQuery(true)
            ->select('id, name, email, chamber, district')
            ->from($db->quoteName('#__mipetition_recipients'))
            ->order('name');
        $db->setQuery($query);

        return $db->loadObjectList();
    }

    public function storeSignature($data)
    {
        $db = $this->getDatabase();

        $recipientId = (int) $data['recipient'];

        $query = $db->getQuery(true)
            ->select('email')
            ->from($db->quoteName('#__mipetition_recipients'))
            ->where('id = :id')
            ->bind(':id', $recipientId);
        $db->setQuery($query);
        $recipientEmail = $db->loadResult();

        if (!$recipientEmail) {
            return false;
        }

        $columns = ['name','email','address','city','zip','recipient_id','message','created'];
        $values  = [
            $db->quote($data['name']),
            $db->quote($data['email']),
            $db->quote($data['address']),
            $db->quote($data['city']),
            $db->quote($data['zip']),
            $recipientId,
            $db->quote($data['message']),
            $db->quote(Factory::getDate()->toSql())
        ];

        $query = $db->getQuery(true)
            ->insert($db->quoteName('#__mipetition_signatures'))
            ->columns($db->quoteName($columns))
            ->values(implode(',', $values));
        $db->setQuery($query);
        $db->execute();

        $mailer = Factory::getMailer();
        $mailer->addRecipient($recipientEmail);
        $mailer->setSubject(Text::_('COM_MIPETITION_EMAIL_SUBJECT'));
        $body = Text::sprintf('COM_MIPETITION_EMAIL_BODY', $data['message'], $data['name'], $data['address'], $data['city'], $data['zip']);
        $mailer->setBody($body);
        $mailer->addReplyTo($data['email'], $data['name']);
        $mailer->isHtml(false);

        try {
            $mailer->send();
        } catch (\Exception $e) {
            // Ignore email errors to not break the request
        }

        return true;
    }
}
